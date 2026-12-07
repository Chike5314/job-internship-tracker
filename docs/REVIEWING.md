# Reviewing and merging

The checklist for whoever reviews a pull request, and the routine for the person
who merges. Chike merges every pull request. Teammates from a different area are
welcome to review and their approval is useful evidence.

## The routine

1. Open the pull request list at least twice a day during a sprint. The board's In Review column is the queue.
2. Read the task issue the pull request closes, and the Jira story it names, including the story's "Done when" line. A pull request is reviewed against the task, not against taste.
3. Check that CI is green and the description is complete. Send an incomplete description back before reading code.
4. Read the diff. Run the branch locally when it changes behaviour you cannot judge from the code.
5. Leave comments as a list of required changes and optional suggestions. Say which is which.
6. Approve when every required change is done. Squash merge with the title `SCRUM-<number> Imperative summary`.
7. Approve the deployment when the Deploy dev run asks for it, after reading its diff output (`docs/CICD.md`).
8. Check that merging closed the task issue. When the last task issue of a story is closed and the change works on the development account, move the story to Done in Jira.

## Every pull request

- [ ] The branch is named `SCRUM-<number>-short-title` and the title starts with the same key.
- [ ] It implements one task and nothing else, and its description has `Closes #<issue number>`.
- [ ] The "Done when" line of the task is demonstrably true, and it moves the story's own line closer.
- [ ] CI is green: backend tests, CDK synth, frontend checks.
- [ ] New behaviour has tests, and no test was deleted or weakened to pass.
- [ ] No secrets, `.env` files, `cdk.out/` or generated output are committed.
- [ ] Comments explain why and name requirement ids. No em dashes anywhere (`docs/writing-conventions.md`).
- [ ] `CLAUDE.md` and other docs change where a decision changed.
- [ ] The description says what was and was not verified.

## By area

**Backend (`src/`)**

- [ ] Handlers use `get_caller`, the router, the error contract and the response shapes in `src/common/`.
- [ ] Every route that needs the caller sits behind the Cognito authorizer, never `public=True`.
- [ ] Ownership is checked: a company reads and changes only its own postings and applications.
- [ ] Status changes go through the state model, as a conditional write that appends to history.
- [ ] A filter on a stored timestamp has an answer to "what writes this field?".
- [ ] Input is validated, and errors use the shared error shapes.
- [ ] Integration tests cover each role on each route they touch.

**Infrastructure (`infrastructure/`)**

- [ ] Resources that hold data live in the persistence stack and are retained outside development.
- [ ] Permissions are as narrow as the function needs. No `*` actions or resources without a reason in a comment.
- [ ] `cdk synth` passes, and the `cdk diff` shows no deletion of a table, bucket or user pool, and no removal of the Google provider.
- [ ] Anything that adds cost, such as a queue consumer or a Bedrock call, has an off switch or a limit.
- [ ] Deployment settings come from CDK context, not from edited source.

**Frontend (`frontend/`)**

- [ ] Every API call it makes has a route in the stack, and `tests/test_route_surface.py` passes.
- [ ] Screens work on a phone first, and a component inside a split pane sizes itself with a container query instead of a media query.
- [ ] Design tokens come from `docs/brand/tokens.json`. `tokens.css` is regenerated, not hand edited.
- [ ] A CSS Module declares its own keyframes.
- [ ] A hook whose one-time initial state depends on query data is mounted only after the query resolves.
- [ ] Text is in English and French where the story calls for it. Interface copy follows the writing conventions.

**AI (`ai_service`, prompts)**

- [ ] The model receives only what the task needs, never name, gender, age, photo or school for match scoring.
- [ ] Results are labelled as AI suggestions and store the model, prompt version and time.
- [ ] No status changes because of a score.
- [ ] The feature still works with AI switched off, showing results as pending.
- [ ] Prompts and logs contain no personal data that the story does not require.

## Extra care for pull requests written with an AI tool

AI assistants make a particular kind of mistake, so look for it:

- an AWS API, a library function or a requirement id that does not exist,
- a test changed or removed so that it passes,
- scope that grew beyond the task: refactors, renamed files, reformatted code,
- confident comments that describe something the code does not do,
- permissions widened to make an error go away,
- files that should not be committed.

Ask the author to explain any block they cannot explain. The author owns the pull
request whichever tool wrote it.

## When to say no

Request changes, or close the pull request with a reason, when it mixes tasks or stories,
skips the tests, changes a decision recorded in `CLAUDE.md` without saying so, or
changes authentication, authorisation or what is sent to a model without a
conversation first. Say it kindly and say what would make it mergeable.

## Reviewing your own pull request

Chike's own pull requests need an approval from a teammate who owns the area
(`.github/CODEOWNERS`). Chike merges after that approval.
