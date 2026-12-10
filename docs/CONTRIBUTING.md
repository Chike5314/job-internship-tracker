# Working on version 2

Version 2 is built in this repository, on the same stacks and the same tests as
version 1. The Software Requirements Specification version 2.3 governs behaviour,
and requirement ids such as FR-15.2 appear in code comments and pull requests.
New here? Start with `docs/ONBOARDING.md`. Working with an AI tool? It follows
`AGENTS.md`.

## Where work is tracked

Work is tracked at two levels.

**Jira** (project SCRUM, "Offerline dev team") holds sprints, epics and user
stories. Sprint 1 runs 1 to 10 December 2026. The board columns are To Do, In
Progress, In Review and Done. Each story carries an owner label (`owner-chike`,
`owner-makane`, `owner-john`) and a "done when" line that says when it can move
to Done. Jira has no sub-tasks.

**GitHub issues** hold the tasks. A story is broken into task issues in this
repository, each small enough for one pull request. A task issue is created from
the Task template, is titled `SCRUM-<story number> Imperative summary`, carries the
`task` label and one area label (`backend`, `frontend`, `infra`, `ai`, `documentation`), and
names its story, what to do and a "done when" line. Chike creates the task issues
for every story and assigns each one to the person who builds it.

**Story status in Jira** follows the pull requests. Claude moves a story to In
Progress when the first pull request for one of its tasks is opened. Chike moves
it to In Review and to Done.

The two stay in step by hand and by the story key. The key in a branch name, a pull
request title or an issue title attaches the work to its story in Jira.

## One task, one branch, one pull request

1. Pick the next open task issue assigned to you (Issues tab, "Assigned to me").
   If a story of yours needs a task that does not exist yet, or a task is too big
   for one pull request, ask Chike, who creates or splits the task issue.
2. Branch from an up to date `dev` as `SCRUM-<number>-short-title`. A story with
   several tasks has several branches, one per task, each with its own short title.
3. Build until the task's "done when" line is true, with tests.
4. Run the checks listed below.
5. Push, and open a pull request into `dev` with the title
   `SCRUM-<number> Imperative summary` and the line `Closes #<issue number>` in its
   description. CI and the smoke and sanity pipeline run on it.
6. Request a review from Chike. Opening the pull request is what moves the story
   to In Progress in Jira, so there is nothing to move by hand.
7. Answer review comments with new commits on the same branch.
8. Chike merges after approval and green checks. Nobody else merges, and
   nobody pushes to `dev`, `testing` or `main`. Merging closes the task issue.
9. Chike promotes `dev` to `testing`, and `testing` to `main`, through pull
   requests that the regression pipeline must pass (`docs/CICD.md`, Branches).
   The pipeline deploys `main` to the development account. Check
   your change there. When every task issue of the story is closed and the story's
   "done when" line is true, Chike moves the story to Done in Jira.

## Commits

- First line: `SCRUM-<number> Imperative summary`, under about 70 characters.
- Body: why the change was made, in a few sentences. The diff already shows what.
- A commit made with an AI tool ends with a `Co-Authored-By:` trailer naming it.
- Keep commits focused. Do not commit generated output, `.env` files or `cdk.out/`.

## A good pull request

- **Small.** A reviewer can read it in twenty minutes. A larger task becomes several
  task issues, each with a pull request that leaves `main` working.
- **Linked.** The description closes its task issue with `Closes #<number>`.
- **Complete template.** Every section of the pull request template is filled in:
  what changed, the requirement ids, the checks you ran with their results, and
  anything you did not verify.
- **Honest about AI.** Say when an AI tool wrote part of it, and confirm you read every
  changed line.
- **Self reviewed.** Read your own diff on GitHub before requesting a review.
- **Tested.** Pure rules have unit tests. Handlers have moto backed integration tests.
  Frontend logic has Vitest tests. A route added or changed passes
  `tests/test_route_surface.py`.
- **Documented.** `CLAUDE.md` changes when a decision changes. Comments name the
  requirement id.
- **Draft first** when it is not ready. Mark it ready when CI is green.

## What CI checks

Three jobs run on every pull request, and all three must pass before a merge:

- **Backend tests** runs `python -m pytest`, including the route surface test.
- **CDK synth** runs `cdk synth` with no AWS credentials.
- **Frontend checks** runs lint, typecheck, tests and the production build.

Run the same commands locally before you push:

```bash
python -m pytest
npx aws-cdk@2 synth --quiet
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build
```

## Review and merge

Chike reviews every pull request, and `docs/REVIEWING.md` is the checklist used.
A teammate from a different area is welcome to review as well. Expect comments, and
treat them as part of the work. When a pull request is approved and CI is green,
Chike squash merges it so `main` carries one commit per task, titled with the
story key.

## After the merge

`main` deploys to the development account in two independent ways. Amplify Hosting
builds the frontend from `main`. The Deploy dev workflow runs the backend stacks
after CI passes and after Chike approves the deployment. Both are described in
`docs/CICD.md`. If a deployed change misbehaves, open a revert pull request. It
follows the same path and the same checks.

## Where new code goes

- A new stack goes in `infrastructure/` as its own file and is added in `app.py`.
  The AI stack for version 2 is `infrastructure/ai_stack.py`.
- A new domain function goes in `src/handlers/<name>_service/`.
- Code that several functions use goes in `src/common/`.
- Screens go in `frontend/src/features/`, grouped by applicant, company and admin.
- A test goes in `tests/`, beside the layer it covers.

## Done means

A task is done when its pull request is merged. A story is Done when every one of
its task issues is closed, its tests pass, `cdk synth` passes, it runs on the development
account and the documents it touches are updated, including `CLAUDE.md` when a
decision changes.
