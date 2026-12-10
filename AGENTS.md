# Rules for AI coding tools working on Offerline

This file is read by Claude Code, Cursor, Copilot, Codex and every other assistant
that works in this repository. A developer using one of them is responsible for
what it produces, and these rules are how that responsibility is shared. Read this
file, then `CLAUDE.md` (the working memory of the project), before changing code.

## The project in six lines

- Offerline tracks job and internship applications for applicants, companies, recruitment partners and admins.
- Serverless AWS backend: AWS CDK in Python, Lambda handlers in Python 3.12, DynamoDB, API Gateway, Cognito, SQS, SNS, SES, S3. AI features use Bedrock and Textract.
- Frontend: React 19, Vite and TypeScript in `frontend/`, hosted on Amplify in a separate AWS account.
- The Software Requirements Specification (version 2.3) governs behaviour. Requirement ids such as FR-15.2 appear in code comments and in pull requests.
- Work is tracked in two places. The Jira project SCRUM holds sprints, epics and user stories. GitHub issues hold the tasks. One task issue is one branch and one pull request.
- Chike reviews and merges every pull request. Nobody pushes to `dev`, `testing` or `main`.

## Reading order

1. `CLAUDE.md` for the decisions that shape the code and the bugs that keep coming back.
2. `docs/ARCHITECTURE.md` for how the parts fit together.
3. `docs/CONTRIBUTING.md` for the branch and pull request process.
4. The GitHub task issue you were given, and the Jira story it names, including the story's "Done when" line.
5. The SRS section the story names, if you were given it.

## Commands to run before every pull request

```bash
python -m pytest                                                    # backend, about 20 seconds
npx aws-cdk@2 synth --quiet                                         # infrastructure compiles
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build
```

Run the parts your change touches at the least, and say in the pull request which
ones you ran. A pull request must pass all three CI jobs before it is reviewed.

## Opening a pull request

Open every pull request the way a careful senior developer would.

1. **One task, one branch, one pull request.** Start from a task issue, whose title begins with its story key, for example `SCRUM-17 Add the role field to the team table`. Branch from the latest `dev` as `SCRUM-<number>-short-title`, using the story number from the issue title. Do not mix a second task or an unrelated cleanup into it.
2. **Title:** `SCRUM-<number> Imperative summary`, for example `SCRUM-17 Add company roles to the team API`.
3. **Commits:** the first line is `SCRUM-<number> Imperative summary` and the body says why the change was made. Several small commits are fine. Commits made with an AI tool end with a `Co-Authored-By:` trailer naming the tool.
4. **Description:** fill in every section of `.github/pull_request_template.md`. Put `Closes #<issue number>` on its own line so the task issue closes when the pull request merges. State what changed, the requirement ids it implements, the commands you ran with their results, and anything you did not verify. An empty section is a reason to send the pull request back.
5. **Size:** a pull request a person can review in twenty minutes. When the task is larger, split it into several task issues, each with its own pull request that leaves `dev` working, and say so in the first one.
6. **Draft until ready.** Open a draft pull request when the work is unfinished and mark it ready only when CI is green and the checklist is complete.
7. **Open it with the GitHub REST API or `gh`,** from a pushed branch, with the base set to `dev`. Request a review from Chike. Do not merge it, approve it, or enable auto merge.
8. **Answer review comments with commits** on the same branch and a short reply per comment. Do not rewrite history on a branch that has been reviewed.
9. **Say what an AI tool did.** The pull request description includes a line such as "Written with Claude Code, reviewed by <name>", and the developer has read every changed line.

## Stories and tasks

Jira holds the planning level: sprints, epics and user stories. GitHub holds the
work level: every task is an issue in this repository.

- **Do not create Jira sub-tasks.** Break a story into task issues on GitHub instead.
- **Chike creates and assigns task issues.** Work only on a task issue assigned to the developer you are helping. A task created for Chike uses the Task issue template: its title starts with the story key (`SCRUM-<number> Imperative summary`), and it carries the `task` label and one area label (`backend`, `frontend`, `infra`, `ai`, `documentation`).
- **One task is one pull request.** Write each task so it can be finished and reviewed in twenty minutes to a few hours, with a "Done when" line a reviewer can check.
- **Reference both.** Pull request titles, branches and commits carry the story key, and the pull request body closes the task issue.
- **Leave Jira to people, with one exception.** Claude, acting for Chike, moves a story to In Progress when the first pull request for one of its tasks is opened. No other tool moves a story, closes a story or edits a sprint unless a person asked for exactly that. A story is done when all of its task issues are closed and its "Done when" line is true.

## Rules that protect the system

These come from bugs that already happened here. `CLAUDE.md` explains each one.

- **Every route the frontend calls must exist in `infrastructure/application_stack.py`.** `tests/test_route_surface.py` checks it. A missing route does not fail loudly. It silently matches another route.
- **A route whose handler calls `get_caller` must not be `public=True`.** An unauthorised route never receives the caller's claims.
- **Deployment settings come from CDK context in `cdk.json`.** Never remove `googleClientId` or `googleClientSecretArn` from it. The Google provider disappears from the user pool when they are missing.
- **Stored documents are immutable** and every upload gets a new key.
- **Nothing runs on a timer unless a scheduled rule exists.** Filtering a stored timestamp against the current time hides overdue records, so ask what writes the field before relying on it.
- **Notifications are driven by the Applications stream,** so a delivery failure cannot undo a status change.
- **Tokens are generated.** Change `docs/brand/tokens.json` and run `npm run tokens`. Never edit `frontend/src/styles/tokens.css` by hand.
- **A CSS Module declares its own keyframes.** A keyframe in a global stylesheet is silently ignored by a module.
- **The frontend runs on port 3000.** The API and bucket CORS rules allow exactly that origin.

## Product rules that code must keep

- AI output is advisory. A person takes every decision about an application or a company, and code never changes a status because of a score.
- Label every AI result as an AI suggestion, and record the model, the prompt version and the time.
- Send a model only what the task needs. Match scoring receives the posting and the parsed CV, never the name, gender, age, photo or school.
- Every feature keeps working when AI is switched off. Scores show as pending and fill in when AI returns.
- Contact details and fees stay on the platform, and a message that asks an applicant for money is held.

## What an assistant must not do

- Do not run `cdk deploy`, `cdk destroy` or any command that changes an AWS account. Deployment to the development account happens through the pipeline after a merge (`docs/CICD.md`).
- Do not commit secrets, `.env` files, `cdk.out/`, or access keys. The Google client secret lives in Secrets Manager and is never pasted anywhere.
- Do not push to `dev`, `testing` or `main`, force push to a shared branch, delete someone else's branch, or merge.
- Do not edit generated files, lock files or `cdk.json` unless the story asks for it.
- Do not delete or weaken a test to make a check pass. Fix the cause.
- Do not invent an AWS API, a library function or a requirement id. Look it up, or ask.
- Do not widen the change. Mention an unrelated problem in the pull request instead of fixing it there.

## Style

- Follow `docs/writing-conventions.md` for every comment, document and line of interface text. The two rules that get broken most: no em dashes, and no framing a feature against an alternative that was only ever discussed in a chat.
- Comments explain why a decision was taken. They name the requirement id instead of restating the rule.
- Match the code around you: the router in `src/common/router.py`, the error contract in `src/common/errors.py`, the response shapes in `src/common/responses.py`, and the components in `frontend/src/ui/`.
- New behaviour comes with tests in the layer it belongs to. Pure rules get unit tests. Handlers get moto backed integration tests.

## When to stop and ask

Stop and ask the developer, who asks Chike, when:

- the story contradicts the SRS or `CLAUDE.md`,
- the change needs a new AWS service, a new table, a new group or a change to a retained resource,
- the change touches authentication, authorisation or what is sent to a model,
- you cannot make CI pass without changing something outside the story.

A question asked early costs less than a pull request that has to be redone.
