# Start here

Welcome to Offerline. This page takes a new developer from nothing to a first
correct pull request. It is written for people and for the AI tools they work
with, so a tool can be pointed at this file as its first instruction.

## What you are building

Offerline is a job and internship application tracker. Applicants build a profile
and a library of CVs and apply to postings. Companies publish postings and move
applications through a pipeline. Recruitment partners present candidates. Admins
verify companies and keep the platform trustworthy. Version 1 is built and runs on
the development account. Version 2 adds company teams, verification documents, CV
parsing, match scores, recommendations and more, in four phases.

## The team

| Person | Area | Typical stories |
|---|---|---|
| Chike Chewakondi Afuh | Infrastructure, AI, delivery pipeline, review and merge | CDK stacks, `ai_service`, shared library |
| Makane Thanks Mosaka | Frontend, some infrastructure | Screens in `frontend/`, Amplify, persistence stack changes |
| Enow John Eyong | Backend | Lambda handlers in `src/handlers/`, data model, APIs |

Chike reviews and merges every pull request. Review from a teammate in a different
area is welcome and speeds things up, and the merge decision stays with Chike.

## Accounts and access

- **GitHub:** accept the collaborator invitation to `Chike5314/job-internship-tracker`.
- **Jira:** accept the invitation to chikechewakondi.atlassian.net and open the SCRUM board. It holds sprints, epics and stories.
- **GitHub issues:** the tasks live in the repository's Issues tab, one issue per pull request sized piece of work.
- **AWS:** most work needs no AWS account, because the tests run against moto. Ask Chike if a story needs the development account.
- **Secrets:** nobody pastes a secret into a chat, an issue or a pull request. The Google OAuth client secret lives in Secrets Manager.

## Set up your machine

Requirements: Python 3.12, Node 22 (`frontend/.nvmrc`), Git.

```bash
git clone https://github.com/Chike5314/job-internship-tracker.git
cd job-internship-tracker

# Backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest                 # about 20 seconds, everything should pass
npx aws-cdk@2 synth --quiet      # the stacks compile

# Frontend
cd frontend
npm ci
cp .env.example .env.local       # already carries the development deployment's values
npm run dev                      # must run on http://localhost:3000
```

Seeded test accounts for the development deployment are in `CLAUDE.md`.

## Read, in this order

1. `CLAUDE.md`: the project's working memory, with the decisions and the bugs that came back.
2. `docs/ARCHITECTURE.md`: the parts and how they fit.
3. `docs/CONTRIBUTING.md`: the branch and pull request process.
4. `AGENTS.md`: the rules your AI tool follows. Point your tool at it.
5. `docs/writing-conventions.md`: how comments, documents and interface text are written.
6. The SRS, Section 1.3 for the reading guide, then the sections your story names.

## Your first task

1. Open the SCRUM board and find the top story in your name. Read its "Done when" line.
2. Open the repository's Issues tab and filter on "Assigned to me". Chike creates the task issues for every story and assigns them, so your work is already there, titled `SCRUM-<number> ...`. If something is missing or too big for one pull request, ask Chike.
3. Create the branch: `git switch -c SCRUM-<number>-short-title` from an up to date `dev`.
4. Build until the task's "Done when" line is true, with tests.
5. Run the checks in `AGENTS.md` and fix what fails.
6. Push and open a pull request using the template, with `Closes #<issue number>` in the description. Request a review from Chike.
7. Answer review comments with commits. Chike merges when it is approved and CI is green, and the merge closes the task issue.
8. After the merge, check your change once it reaches the development account. Jira follows on its own: the story moved to In Progress when your first pull request opened, and Chike moves it to Done when every task is closed.

## Working with an AI tool

- Start every session by pointing the tool at `AGENTS.md` and `CLAUDE.md`, then at your GitHub task issue and the Jira story it names.
- Give it one task at a time.
- Read every line it changes before you push. You are the author of the pull request.
- Ask it to run the checks and to fill in the pull request template, and read what it reports.
- Tell it to stop and ask when the story and the SRS disagree.

## Where to ask

Ask in the team chat, tag Chike on the pull request, or comment on the task issue so the answer stays with the work.
