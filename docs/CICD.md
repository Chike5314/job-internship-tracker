# CI/CD

How a change travels from a branch to the development account, and the one-time
setup that makes it work. Continuous integration runs on every pull request.
Continuous delivery runs after a merge and waits for Chike's approval.

```mermaid
flowchart LR
  pr["Pull request<br/>SCRUM-n branch"] --> ci["CI<br/>backend tests, CDK synth,<br/>frontend checks"]
  ci --> review["Review<br/>Chike, CODEOWNERS"]
  review --> merge["Squash merge<br/>into main"]
  merge --> ci2["CI on main"]
  ci2 --> gate{"Approve<br/>dev deployment"}
  gate --> deploy["Deploy dev<br/>cdk diff, guard, cdk deploy,<br/>smoke test"]
  merge --> amplify["Amplify Hosting<br/>builds frontend"]
```

## The two pipelines

| | What it builds | Trigger | Where |
|---|---|---|---|
| CI | Nothing. It proves the change is sound. | Every pull request into `main`, and every push to `main` | `.github/workflows/ci.yml` |
| Deploy dev | The `jiat-dev-persistence` and `jiat-dev-application` stacks | CI passes on `main`, then Chike approves | `.github/workflows/deploy-dev.yml` |
| Frontend hosting | The React app | Any push to `main` | Amplify Hosting, in the frontend AWS account |

The frontend and the backend deploy independently on purpose. The frontend changes
far more often than the infrastructure, and Amplify is connected through the AWS
Console by hand. It stays out of CDK.

## CI in detail

Three jobs, each named so branch protection can require it:

- **Backend tests** installs `requirements-dev.txt` and runs `python -m pytest`, including `tests/test_route_surface.py`.
- **CDK synth** runs `cdk synth` with no AWS credentials. A broken stack fails here instead of at deploy time.
- **Frontend checks** runs `npm ci`, lint, typecheck, Vitest and `npm run build`, the same sequence Amplify runs.

## Deploy dev in detail

1. The workflow starts when CI succeeds on a commit on `main`. It can also be started by hand from the Actions tab.
2. It pauses at the `dev` environment until the required reviewer (Chike) approves.
3. It assumes the AWS role `jiat-dev-github-deploy` through GitHub's OIDC token. No access key is stored anywhere.
4. It runs `cdk diff --all` and prints the result in the job log.
5. A guard fails the run when the diff deletes a table, a bucket, the user pool or the Google identity provider. These are the resources a deployment has damaged or nearly damaged before. The run stops for a person to look.
6. It runs `cdk deploy --all` and writes the stack outputs.
7. `scripts/smoke_test.py` calls the public `GET /jobs` route on the new deployment and expects a 200.

When the guard fires for a change that is intended, the change goes through a
reviewed pull request that says so, and Chike deploys it by hand from his own
machine, as version 1 was deployed.

## One-time setup

Chike does these once. The workflow skips itself, without failing, until step 2 is
done.

**Step 1. Create the deploy role in AWS.** In the development account
(`400294419066`, `us-east-1`), deploy `docs/cicd/github-oidc-role.yaml`:

```bash
aws cloudformation deploy \
  --template-file docs/cicd/github-oidc-role.yaml \
  --stack-name jiat-dev-github-oidc \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1
aws cloudformation describe-stacks --stack-name jiat-dev-github-oidc \
  --query "Stacks[0].Outputs[?OutputKey=='DeployRoleArn'].OutputValue" --output text
```

If the account already has the GitHub OIDC provider, add
`--parameter-overrides CreateOidcProvider=false ExistingOidcProviderArn=<arn>`. If
the account was bootstrapped with a custom qualifier, add `CdkQualifier=<value>`.
Check the bootstrap with `aws cloudformation describe-stacks --stack-name CDKToolkit`.

**Step 2. Tell GitHub the role.** Repository Settings, Secrets and variables,
Actions, Variables tab: add `AWS_DEPLOY_ROLE_ARN` with the ARN from step 1. It is a
variable and not a secret, because an ARN is not sensitive.

**Step 3. Create the `dev` environment.** Settings, Environments, New environment,
named `dev`. Add Chike as a required reviewer. Restrict deployment branches to
`main`. Leave "Prevent self-review" off, because Chike merges and approves.

**Step 4. Protect `main`.** Settings, Rules, Rulesets, New branch ruleset, target the
default branch, enforcement Active:

- Require a pull request before merging: 1 approval, dismiss stale approvals when new commits are pushed, require review from Code Owners, require conversation resolution.
- Require status checks to pass: **Backend tests**, **CDK synth**, **Frontend checks**, with the branch up to date before merging.
- Block force pushes and restrict deletions.
- Bypass list: Chike only, for emergencies.

GitHub gives every collaborator with write access the merge button once these rules
pass. The team agreement that only Chike merges is a rule of the team, and this
setup enforces everything else.

**Step 5. Turn on secret scanning and push protection.** Settings, Code security.
Both are free on a public repository.

**Step 6. Connect GitHub to Jira** from the Jira side so branches and pull requests
named `SCRUM-<n>` attach to their stories. Tasks need no connection: they are GitHub
issues in this repository, and a pull request closes its task with `Closes #<number>`.

## Doing a deployment by hand

Actions tab, Deploy dev, Run workflow, branch `main`. Use it to redeploy after an
AWS side fix, or after a run was rejected.

## Rolling back

Open a pull request that reverts the merge. It runs the same checks and the same
deployment. Resources in the persistence stack are retained, so a revert cannot
bring back a table that was deleted. That is why the guard exists.

## Cost

GitHub Actions minutes are free for a public repository. The deploy role has no
permissions of its own beyond reaching the CDK bootstrap roles. Deploying an
unchanged stack costs nothing in AWS.

## Production

Production is out of scope until the version 1 data migration (SCRUM-26) has been
rehearsed. It will use a separate AWS account, its own role, an environment named
`prod` with a required reviewer, and `-c stage=prod`.
