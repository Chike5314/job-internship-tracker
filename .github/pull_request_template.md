## What this changes

<!-- Two or three sentences on what changed and why. -->

Jira story: SCRUM-
Closes #
Requirements: <!-- for example FR-15.2, FR-15.5 -->

## How it was checked

<!-- Paste the command and its result. Mark what applies. -->

- [ ] `python -m pytest`
- [ ] `npx aws-cdk@2 synth --quiet` (infrastructure changes)
- [ ] `tests/test_route_surface.py` passes (any route added or changed)
- [ ] Frontend: lint, typecheck, `npm test`, `npm run build` (frontend changes)
- [ ] Tried on the development account or locally (say which, and what you did)

**Not verified:** <!-- anything you could not check, or "nothing" -->

## Screens

<!-- Frontend changes: a screenshot or short recording at phone width and desktop width. Delete this section otherwise. -->

## Risk and deployment

- [ ] No table, bucket, user pool or identity provider is deleted or replaced
- [ ] `cdk.json` context values, including the Google provider, are unchanged
- [ ] No new permission wider than the function needs
- [ ] Nothing here needs a manual step after deployment (if it does, list it below)

<!-- Manual steps, new context values, or rollback notes. -->

## Before you request a review

- [ ] The branch is named `SCRUM-<number>-short-title` and the title starts with the same key
- [ ] This pull request implements one task and nothing else, and `Closes #` names its task issue
- [ ] I read every changed line, including any written by an AI tool
- [ ] Docs changed where a decision changed (`CLAUDE.md`, `docs/`)
- [ ] No secrets, `.env` files or `cdk.out/` are committed
- [ ] No em dashes in comments, documents or interface text

**AI assistance:** <!-- for example "Written with Claude Code, reviewed by <name>", or "None" -->
