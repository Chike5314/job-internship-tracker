# Working on version 2

Version 2 is built in this repository, on the same stacks and the same tests as
version 1. The governing document is the Software Requirements Specification
version 2.1, and requirement identifiers such as FR-15.2 appear in code comments.

## Where work is tracked

The Jira project SCRUM ("Offerline dev team") holds every story. Sprint 1 runs
1 to 10 December 2026. The board columns are To Do, In Progress, In Review and
Done. Each story carries an owner label (`owner-chike`, `owner-makane`,
`owner-john`) and a "done when" line that says when it can move to Done.

## One story, one branch, one pull request

1. Take the top story in your name from To Do and move it to In Progress.
2. Branch from `main` as `SCRUM-<number>-short-title`.
3. Build until the story's "done when" line is true.
4. Open a pull request whose title starts with the key, for example
   `SCRUM-105 Team API roles`. Jira links the branch and moves the card.
5. Move the card to In Review. Someone from a different area reviews it, and
   Chike reviews infrastructure changes.
6. After approval and a green CI run, merge into `main`, check it on dev, and
   move the card to Done.

Nobody pushes to `main` directly. Amplify Hosting builds the frontend from
`main`, so a merge there is a release of the frontend.

## What CI checks

Three jobs run on every pull request, and all three must pass before a merge:

- **Backend tests** runs `python -m pytest`, including the route surface test.
- **CDK synth** runs `cdk synth` with no AWS credentials.
- **Frontend checks** runs lint, typecheck, tests and the production build.

Run the same commands locally before opening the pull request:

```bash
python -m pytest
npx aws-cdk@2 synth --quiet
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build
```

## Where new code goes

- A new stack goes in `infrastructure/` as its own file and is added in `app.py`.
  The AI stack for version 2 is `infrastructure/ai_stack.py`.
- A new domain function goes in `src/handlers/<name>_service/`.
- Code that several functions use goes in `src/common/`.
- Screens go in `frontend/src/features/`, grouped by applicant, company and admin.
- A test goes in `tests/` beside the layer it covers.

## Done means

A story is Done when its tests pass, `cdk synth` passes, it runs on dev and the
documents it touches are updated, including `CLAUDE.md` when a decision changes.
