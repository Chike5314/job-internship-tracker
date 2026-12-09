# CI/CD

How a change travels from a task branch to the development account, the pipelines
that test it on the way, and the one-time setup that makes it work.

```mermaid
flowchart LR
  task["Task branch<br/>SCRUM-n-short-title"] -->|pull request| dev["dev"]
  dev -->|pull request| testing["testing"]
  testing -->|pull request| main["main"]
  task -. "CI + smoke and sanity" .-> dev
  dev -. "CI + regression" .-> testing
  testing -. "CI + regression" .-> main
  main --> gate{"Approve<br/>dev deployment"}
  gate --> deploy["Deploy dev<br/>cdk diff, guard, cdk deploy,<br/>deployed smoke test"]
  main --> amplify["Amplify Hosting<br/>builds frontend"]
```

## Branches

| Branch | Holds | Receives changes from | Guarded by |
|---|---|---|---|
| `dev` | Finished tasks, integrated with each other | Task branches, one pull request per task issue | CI, Smoke and sanity tests |
| `testing` | The release candidate the team tests together | A pull request from `dev` | CI, Regression tests |
| `main` | What is deployed | A pull request from `testing` | CI, Regression tests, then Deploy dev |

Everyone branches from `dev` and opens pull requests into `dev`. Chike promotes
`dev` to `testing` when a set of tasks is ready to be tested together, normally
once or twice a sprint, and `testing` to `main` when the regression run on
`testing` is green and the team has tried the build. Promotion pull requests use a
merge commit, not a squash, so the task commits keep their story keys on every
branch. Nobody pushes to the three branches directly.

A fix found on `testing` goes through a task branch into `dev` and is promoted
again, so the three branches never disagree.

## The pipelines

| Workflow | What it proves | Trigger | File |
|---|---|---|---|
| CI | Backend tests, CDK synth and frontend checks pass | Every pull request into `dev`, `testing` or `main`, and every push to `main` | `.github/workflows/ci.yml` |
| Smoke and sanity tests | The build stands up, and the change works where it landed | Every pull request into `dev`, every push to `dev`, or by hand | `.github/workflows/smoke-sanity.yml` |
| Regression tests | Nothing that already worked has broken | Every pull request into `testing` or `main`, every push to `testing`, nightly at 02:00 Douala time, or by hand | `.github/workflows/regression.yml` |
| Deploy dev | The `jiat-dev-persistence` and `jiat-dev-application` stacks | CI passes on `main`, then Chike approves | `.github/workflows/deploy-dev.yml` |
| Frontend hosting | The React app | Any push to `main` | Amplify Hosting, in the frontend AWS account |

The frontend and the backend deploy independently on purpose. The frontend changes
far more often than the infrastructure, and Amplify is connected through the AWS
Console by hand. It stays out of CDK.

## Smoke and sanity in detail

Two jobs, the second only when the first passes, so a broken build reports one
clear failure.

**Smoke** asks whether the build stands up at all, in about three minutes:

- every backend module compiles (`python -m compileall`),
- the tests marked `smoke` pass: one critical path per service, such as a company
  registering, a verified company publishing, an applicant submitting, a recruiter
  opening an application, an interview being scheduled, and the route surface,
- `cdk synth` succeeds,
- the frontend installs and builds.

**Browser smoke** runs beside it: Playwright opens the built app in Chromium, at
desktop and phone width, and checks the landing page, the postings list, a posting
page and the sign in form. These are the browser tests tagged `@smoke`.

**Sanity** looks closely at the change:

- the tests marked `sanity` pass: who may read and change what, the state model,
  CORS, the identity trigger and the interview calendar rules,
- then every test file that covers the code the change touched.
  `scripts/select_sanity_tests.py` maps changed paths to test files. A change to
  `src/common/`, `tests/conftest.py`, `pytest.ini` or the requirements runs the
  whole suite, because it reaches every handler.

**Deployed smoke** runs on pushes to `dev` and on manual runs once the repository
variable `DEV_API_URL` holds the development API URL (setup step 7). It calls three
routes on the live API with `scripts/smoke_test.py`: the public posting list must
answer 200 with JSON, `GET /jobs/mine` without a token must answer 401, and a
posting that does not exist must answer 404. It reads and never writes. A manual
run can name any API URL.

To mark a test, add `@pytest.mark.smoke` or `@pytest.mark.sanity` above it, or set
`pytestmark` for a whole module. `pytest.ini` declares both markers and rejects any
other unknown marker. Keep smoke small: one test per critical path, so the stage
stays fast. Run a stage locally with `python -m pytest -m smoke` or
`python -m pytest -m sanity`.

## Regression in detail

The full suite on everything, with reports:

- **Backend regression** runs every pytest test with coverage. It fails when
  coverage of `src/` drops under 65 percent (it is 69 percent today). Raise the
  floor as coverage grows. The JUnit and coverage reports are kept as run artifacts
  for 14 days, and the run summary shows the pass count.
- **CDK synth** proves the stacks still synthesise.
- **Frontend regression** runs `npm ci`, lint, typecheck, Vitest, the build, and
  every Playwright browser test at desktop and phone width. The HTML report is kept
  as a run artifact.

## Browser tests (Playwright)

They live in `frontend/e2e/`, configured by `frontend/playwright.config.ts`.

- `frontend/e2e/smoke.spec.ts`: the `@smoke` tests, one per main public page.
- `frontend/e2e/navigation.spec.ts`: search, a missing posting, the route guards
  that send a signed out visitor to sign in, and the not found page.
- `frontend/e2e/applicant.spec.ts`, `company.spec.ts`, `admin.spec.ts`: the
  signed in journeys. Applying with a saved CV, my applications, the profile and
  notifications; the company overview, postings, pipeline, application review,
  interviews and applicants; the admin overview and companies list. Each file
  also has one `@smoke` test, and the applicant and company files check that a
  signed in user cannot open another role's app.
- `frontend/e2e/fixtures.ts`: answers every call to the API, so the tests need no
  AWS account and never touch real data. A GET it does not know, and every write
  except sending an application, answers 404, so a page that starts calling a
  new route fails its test.
- `frontend/e2e/data.ts`: the world the tests run in. One verified company with
  three postings and a draft, one applicant with two applications, one company
  waiting for verification. Shapes follow `src/api/types.ts`.
- `frontend/e2e/auth.ts`: the fake sign in. It puts unsigned tokens for the
  chosen role where Amplify keeps its session, so the app starts signed in and
  Cognito is never called.

To write a signed in test, put `test.use({ role: 'company' })` (or `'applicant'`,
`'admin'`) at the top of the file. Anything the page should show goes in
`data.ts`; a new route the page calls goes in the table in `fixtures.ts`.

The app is built with a fake API host and served by `vite preview` on port 3000.
Run them locally from `frontend/`:

```bash
npx playwright install chromium   # once
npm run e2e:smoke                  # the smoke set
npm run e2e                        # everything
npx playwright show-report         # after a failure, with screenshots and traces
```

A new page or journey gets a browser test in `frontend/e2e/`. Tag it `@smoke` in
its title only when it is a main path that must work on every change.

The nightly run tests `testing` and `main` side by side, so a dependency release
that breaks something is caught before anyone merges. A manual run can test any
branch, tag or commit.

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
7. `scripts/smoke_test.py` runs the deployed smoke checks against the new deployment: the public posting list, a private route without a token, and a missing posting.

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

**Step 4. Protect the three branches.** Settings, Rules, Rulesets, New branch
ruleset, enforcement Active. Make one ruleset per branch:

| Ruleset | Target | Required status checks |
|---|---|---|
| Protect dev | `dev` | Backend tests, CDK synth, Frontend checks, Smoke, Browser smoke, Sanity |
| Protect testing | `testing` | Backend tests, CDK synth, Frontend checks, Backend regression (this change), CDK synth (this change), Frontend regression (this change) |
| Protect main | default branch | the same as `testing` |

In each one:

- Require a pull request before merging: 1 approval, dismiss stale approvals when new commits are pushed, require review from Code Owners, require conversation resolution.
- Require the status checks above, with the branch up to date before merging. A check appears in the picker only after it has run once, so add them after the first pull request into that branch.
- Block force pushes and restrict deletions.
- Bypass list: Chike only, for emergencies.

GitHub gives every collaborator with write access the merge button once these rules
pass. The team agreement that only Chike merges is a rule of the team, and this
setup enforces everything else.

Also set `dev` as the default branch (Settings, General, Default branch), so new
pull requests and clones start from it.

**Step 5. Turn on secret scanning and push protection.** Settings, Code security.
Both are free on a public repository.

**Step 6. Connect GitHub to Jira** from the Jira side so branches and pull requests
named `SCRUM-<n>` attach to their stories. Tasks need no connection: they are GitHub
issues in this repository, and a pull request closes its task with `Closes #<number>`.

**Step 7. Point the deployed smoke test at the API.** After the first deployment,
copy the `ApiUrl` output of `jiat-dev-application` and add it as the repository
variable `DEV_API_URL` (Settings, Secrets and variables, Actions, Variables). The
deployed smoke job skips quietly until it exists.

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
