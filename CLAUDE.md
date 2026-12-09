# Offerline: Job and Internship Application Tracker

Read this file first. It is the working memory for this repository and it is
written for an assistant picking the project up with no prior conversation.

Serverless AWS backend. AWS CDK in Python, Lambda handlers in Python 3.12.
Product brand name is Offerline. Positioning line: "Opportunity, organized.
Success, accelerated." Tagline: "Real Opportunities. Right Here."

Governing document: `docs/Offerline_SRS_v2.2.pdf`. The v2.0 DOCX and the v1.5
working copy and v1.2 submission copy are retained as historical references.
Requirement identifiers in code comments, such as FR-16.3, refer to the current
SRS.

## Status

The version 1 backend is feature complete and deployed to a development account:
AWS account `400294419066`, region `us-east-1`, stacks
`jiat-dev-persistence` and `jiat-dev-application`. `scripts/seed.py` has run
against it twice, confirming idempotency, and populated it with a verified
company, three published postings, two applicants with CVs, and five
applications spread across the pipeline including one scheduled interview.
Version 2 work includes company team membership and the FR-16.1 to FR-16.3
company verification flow, company Admin review and the verified-only posting
gate, plus talent-partner registration and evidence review. Company and partner
review decisions are written atomically with item and overall audit metadata.
Pre-screen results currently carry `NOT_RUN` until document extraction is
connected. Draft postings remain available before company verification.

The legacy company migration is implemented in
`scripts/migrate_legacy_companies.py`. Company runtime data uses the new
`Organisations` table, preserving each existing `companyId` as
`organisationId`; all company authorization uses the Cognito `Companies` group.
The migration has synthetic dry-run, apply, rollback and idempotency tests. It
has not been deployed or run against a production-shaped snapshot. Read
`docs/legacy-company-migration.md` before deploying: the sanitized snapshot
dry-run is a required sign-off, the CLI requires an explicit v1 timestamp
cutoff, and company traffic must stay paused through the staged rollout.
`Recruiters` remains provisioned as an empty rollback group during the
transition window.

Cognito hosted UI: `https://jiat-dev.auth.us-east-1.amazoncognito.com`. The app
client only allows the authorization code OAuth flow with callback
`http://localhost:3000` (no frontend listens there yet, so after sign in the
`code` has to be read out of the failed redirect URL and exchanged by hand at
`/oauth2/token`). The app client also only allows `ALLOW_USER_SRP_AUTH`, which
is why `scripts/seed.py` signs in through `pycognito` rather than
`USER_PASSWORD_AUTH`.

**This is the project's recurring bug, and it has now landed four times.** A
route that the frontend calls but the stack never declared does not fail
loudly. API Gateway matches the request against whatever resource it does have,
so `GET /companies/mine` silently became `GET /companies/{id}` with an id of
"mine", answered by a public route that can never see its caller, while
`GET /jobs/mine/{id}` matched nothing and returned 403 with a message about
authentication. From a browser both read as "the backend is not sending data".
The four that were missing, `GET /companies/mine`, `GET /jobs/mine/{id}`,
`POST /companies/logo-upload-url` and `POST /profile/cvs`, now exist.
`tests/test_route_surface.py` compares every `http.*` call in `frontend/src/api`
against the route table in `application_stack.py` and fails on a mismatch, so
the next one is caught in the suite rather than in somebody's browser. It ranks
a literal segment above a path parameter, the way API Gateway does, which is
exactly the distinction that hid `/companies/mine`.

First deploy also surfaced one real bug, now fixed: `GET /jobs` carries no
Cognito authorizer (`AuthorizationType.NONE`), since anonymous browsing has to
work, and a route with no authorizer attached never gets
`requestContext.authorizer.claims` populated by API Gateway no matter what a
client sends. The `mine=true` query flag that used to live on that route could
therefore never see a signed in caller. Fixed by splitting a separate,
authorizer-protected `GET /jobs/mine` off from the public `GET /jobs`. It bit
again on 2026-10-09: `POST /companies` was `public=True` but needs its caller,
whose id becomes the company id, so every company sign-up answered 401 from
the handler. It now carries the authorizer; the confirm page signs the new
account in first, so a token is always there. Any route whose handler calls
`get_caller` must not be `public=True`.

## Layout

```
app.py                     CDK entry point
infrastructure/
  config.py                deployment settings read from CDK context
  persistence_stack.py     tables, documents bucket, Cognito pool, identity trigger
  application_stack.py     Lambda functions, REST API, queues, topics, schedules
src/common/                shared code, described in README.md
src/handlers/              six domain functions plus the Cognito trigger
tests/                     unit tests and moto backed integration tests
scripts/seed.py            demo and dev data, safe to run more than once
frontend/                  React + Vite SPA, applicant experience so far, see below
docs/writing-conventions.md    how everything in this project is written
docs/brand/                design tokens and logo files, the frontend's source of truth
```

## Working on version 2

Sprints, epics and user stories live in the Jira project SCRUM. Tasks live in GitHub
issues, one per pull request, titled with their story key. Branch names, pull request rules, the CI
checks and where new code goes are in `docs/CONTRIBUTING.md`. Task branches merge
into `dev`, which is promoted to `testing` and then to `main`. CI runs on pull
requests into all three, the smoke and sanity pipeline guards `dev`, and the
regression pipeline guards `testing` and `main` (`docs/CICD.md`).

Every AI coding tool working in this repository follows `AGENTS.md`, which sets
out how to branch, commit and open a pull request. New developers start at
`docs/ONBOARDING.md`. `docs/ARCHITECTURE.md` describes the parts,
`docs/REVIEWING.md` is the reviewer's checklist, and `docs/CICD.md` covers the
pipeline: CI on every pull request, then a Deploy dev workflow that waits for
Chike's approval after a merge. Chike reviews and merges every pull request.

## Frontend

`frontend/` is a React 19 + Vite + TypeScript SPA, not yet a separate repo (see
`frontend/README.md` if one exists, otherwise this section). Three apps in
one: applicant, company and admin. The applicant side: sign up and sign in
through custom branded forms
(`aws-amplify`'s Auth module, since the app client only allows
`ALLOW_USER_SRP_AUTH`), browse and filter postings, apply through a form
rendered entirely from a posting's `documentRequirements`, track applications,
respond to offers and interviews, edit a `SUBMITTED` application, manage a
profile and CV library, and notifications.

The company app is under `features/company/`: overview, postings, the posting
editor, a per-posting pipeline board with a reject bin, the interview calendar,
analytics, the company profile, and the applicants directory. That last one is
the only recruiter view organised by person rather than by posting, which is
what makes a repeat applicant visible at all; it is a two-pane list and detail
like the applicant side's applications page, with the selected person in the
path so a candidate is a link somebody can send.

Talent partners register as an independent recruiter, an agency or a placement
office. They upload the evidence appropriate to that type and track item-level
Admin review on `/partner/verification`. The Admin queue at `/admin/partners`
shows evidence, pre-screen status and findings, records per-item decisions, and
sets the overall verification status. Independent recruiters have an Admin
identity checklist item and do not upload an identity image.

One application is read in two places: the drawer over the pipeline board for
a quick look, and `ApplicationReviewPage` at
`/company/postings/:jobId/applications/:applicationId`, which frames the
documents in the page (PDFs and images, through the `documentPreviewUrls` the
recruiter view carries, presigned with an inline disposition) and steps through
the posting's applications in board order. Both render `DrawerContent`; the
page passes `layout="page"`, which drops the drawer's documents list.

Below 900px the side rail folds behind a menu button, and below 720px so does
the landing page's top bar. Both stay open only on the page they were opened
from, rather than resetting state in an effect.

Design tokens are generated, not hand authored: `frontend/scripts/build-tokens.mjs`
reads `docs/brand/tokens.json` directly and writes `frontend/src/styles/tokens.css`,
which is committed. Changing the design system means editing `tokens.json` and
re-running `npm run tokens` (or just `npm run dev`, which runs it first).

To run it: `cd frontend && npm install`, copy `.env.example` to `.env.local`
(already carries the dev deployment's values), then `npm run dev`. **Must run
on port 3000**: the deployed API's CORS and the documents bucket's CORS rule
are both scoped to exactly `http://localhost:3000`, and `strictPort: true` in
`vite.config.ts` is what stops Vite from silently moving to 3001 and turning
every API call into a confusing CORS failure. Seeded test accounts (from
`scripts/seed.py`, password `SeedData!2026` for both): `amara.nwosu@example.com`
and `diego.santos@example.com`.

Two things worth knowing before touching this code again:

- **`useReducer`'s lazy initializer only runs once.** `useApplyForm` derives its
  starting state from `requirements` and `cvs`, but React hooks can't be
  called conditionally, so it has to be called before a page's loading guard
  can return early. If the CVs query hasn't resolved yet on that first call,
  the initializer freezes on an empty CV list forever, even after the real
  data arrives. Fixed on `ApplyPage` by splitting the data-loading shell from
  the actual form (`ApplyFormPanel`), which only mounts once every query it
  depends on has resolved. Any future hook whose one-time initial state
  depends on query data needs the same split, not a loading spinner placed
  after the hook call.
- **A row that lays itself out against the viewport will be wrong here.** The
  applicants list is the whole page below the split and a little over half of it
  above, so its width does not follow the window's: a 900px window gives a wider
  list than a 1200px one, where the detail pane opens beside it. `ApplicantRow`
  is sized with `@container applicant-list` against `.rows` instead. Any other
  component that lives in one pane of a split needs the same treatment, and a
  media query will look right at the width you test and wrong at the next one.
- **A CSS Module cannot use a keyframe defined in a global stylesheet, and
  fails silently when it tries.** CSS Modules rewrites every `animation-name`
  into the module's hashed namespace, so `animation: m3-rise ...` in a
  `.module.css` compiles to `_m3-rise_<hash>_1`, while `@keyframes m3-rise` in
  the global `styles/m3.css` keeps its plain name. Nothing matches, nothing
  errors, and the element simply never moves. Every load-time entrance on the
  landing page and the auth screen was dead this way, including the hero, and
  it was only found by asking the browser for `getAnimations()` and getting an
  empty list back. `:global()` is rejected by this toolchain in both the
  `animation` shorthand and `animation-name`, so a module that needs a keyframe
  declares it in that module. The scroll-driven animations in the same file
  always worked because their keyframes are local. Before trusting any new
  animation, check `getAnimations().length` on the element rather than reading
  `animationName`, which is populated whether or not the keyframes exist.
- **A CSS Modules import to a file that doesn't exist is invisible to
  `tsc`.** Vite's ambient types accept any `*.module.css` path whether or not
  it's actually on disk; only the bundler catches a missing one, at dev or
  build time, not typecheck. Caught once this way (`LandingPage.module.css`)
  during verification, not before.

## What is built

- Two CDK stacks split by whether a resource holds data that cannot be
  recreated. `persistence_stack.py` retains everything outside development;
  `application_stack.py` is safe to destroy and redeploy.
- Five DynamoDB tables with the indexes from SRS section 4, the Applications
  stream, the Notifications TTL.
- Private documents bucket with encryption and an exports lifecycle rule.
- Cognito user pool, three groups, optional Google identity provider.
- SQS submission queue with a dead letter queue at three attempts, SNS recruiter
  topic, hourly posting expiry rule.
- Six domain Lambda functions and 40 REST routes behind a Cognito authorizer
  (all but a handful of public, anonymous-friendly ones, such as the posting
  listing and detail views and `GET /companies/{id}`).
- Identity trigger on the user pool. Post confirmation covers email and password
  sign up; pre token generation covers Google and writes the group into the token
  being issued. It lives in the persistence stack because attaching a trigger
  from the application stack is a CloudFormation cycle.
- Recruiter alerts end to end. Each verified company is subscribed to the one
  topic with a filter policy on its own `companyId`, removed again on suspension.
  SNS is the recruiter channel and SES is the applicant channel, so no event goes
  out twice.
- Admin capability: verify, reject, suspend, list by status, create a company
  account directly, and a platform overview. Moderation decisions append to a
  history rather than overwriting.
- Company verification: RCCM and NIU are stored on the company record, and
  Owners upload evidence under `company-verification/<companyId>/...`.
  Platform Admins and company Owners receive backend-authorized presigned reads.
- Company publication: Owners and Recruiters may save drafts before
  verification. Every transition to `PUBLISHED` requires status `VERIFIED`,
  including reopening a closed posting.
- Talent-partner verification: the `TalentPartners` group, registration and
  evidence routes, private evidence reads, Admin review queue, item checklist,
  partner-type approval requirements, and atomic overall/item decisions.
- Company interview calendar on a sparse GSI.
- 314 tests in two layers: unit tests over the pure rules, and integration tests
  running the real handlers against moto with DynamoDB and its indexes, S3, SQS,
  SNS, SES and Cognito standing up in process.

```bash
pip install -r requirements-dev.txt
python -m pytest                        # everything
python -m pytest -m "not integration"   # unit tests
```

## Decisions that shape the code

### Company organisation membership

Version 2 team accounts use a separate Members DynamoDB table with a composite
key of `companyId` and `userId`, plus `UserMembershipIndex` for reverse lookup.
The row stores `role` as `OWNER`, `RECRUITER`, or `VIEWER`, and `status` as
`INVITED`, `ACTIVE`, or `REMOVED`.

Pre-version-2 company records are copied by the migration command, with the
original login assigned as the active Owner. The `companyId` remains unchanged
across Organisations, postings and applications. Runtime lazy membership
migration can add the original login as Owner when an Organisation row already
exists without its membership. Admin-created companies receive an organisation
identifier and an Owner membership for the new company login.

Team authorization is resolved in `src/common/team.py`, not from a Cognito
group alone. All company team members hold the Companies group; Owners and
Recruiters may perform writes, while Viewers may read postings, pipelines,
applications, analytics, and interviews. Non-members receive a 403.

`protect_last_owner`, `change_member_role`, and `remove_member` preserve the
FR-15.5 rule that a company always retains at least one Owner. Frontend role
guards hide write controls for Viewers, while backend checks remain authoritative.

### Team invitations

FR-15.3 team invitations use a separate Invitations DynamoDB table. Each invite
contains a SHA-256 token hash, organisation identifier, invited email, role,
expiry, and lifecycle status. The raw token is generated with
`secrets.token_urlsafe(32)`, sent only in the SES email link, and never stored.
Invites expire after seven days and become active membership only after acceptance
from the Cognito account whose email matches the invite.

FR-15.4 role changes and removals update the live Members row. Backend handlers
resolve membership from DynamoDB on every protected request, so a removed member
or a member demoted to Viewer loses organisation access immediately. The existing
last-Owner guard blocks removal and demotion of the final Owner.

Change any of these only deliberately. Each one was argued through and several
reverse an earlier approach.

- A recruiter account is the company. `companyId` is the Cognito subject
  identifier and there is no separate person record behind it.
- CVs are attached per application, because a person applying to different kinds
  of role needs a different CV for each. Every upload gets a new key and the ten
  most recent are offered for reuse. There is no default CV and no version chain.
- Storage is immutable; the application is not. An application stays editable
  while it is `SUBMITTED` and freezes the first time a recruiter opens it, which
  is a conditional write so two recruiters produce one history entry.
- Required documents come from the posting, never from the opportunity type. The
  type only pre fills a default set the recruiter then adjusts. A posting that
  drops the authorisation letter must accept applications without one.
- Notifications are driven by the Applications stream, not by the request, so a
  delivery failure cannot roll back a status change already written.
- Analytics are computed on read from `statusHistory`. There is no analytics
  store. SRS section 8.3 records when that would need revisiting.
- The company interview calendar is a sparse GSI. An application carries
  `nextInterviewAt` and a `nextInterview` snapshot only while it has an interview
  nothing has closed out, so rows enter and leave the index by themselves. Every
  place an interview or a status changes goes through `src/common/interviews.py`.
- Interviews run in rounds inside the one `INTERVIEW_SCHEDULED` status; there is
  no status per round. Each interview entry carries `round` and an optional
  `roundLabel`. One round is open at a time: the recruiter reschedules, cancels
  or marks it `COMPLETED` before the next is booked, and the next round is one
  past the last completed, so a declined round re-booked keeps its number. Only
  the first round writes a status history entry, so the funnel never counts the
  stage twice. The bulk status route refuses a move to interview; the board
  books several back to back through the single interview route instead.
- **The clock is not a writer.** Nothing runs on a timer in this system, so an
  interview whose time has simply passed still carries `nextInterviewAt`, with a
  value now in the past, and the application still says `INTERVIEW_SCHEDULED`.
  `GET /companies/{id}/interviews` therefore takes no lower bound unless one is
  asked for, and splits the result into `interviews` (ahead) and
  `awaitingOutcome` (passed, any age). A window starting at now dropped exactly
  the overdue ones, which left the overview counting an application at
  `INTERVIEW_SCHEDULED` while every interview screen showed nothing, with no way
  to find it. Any future query that filters on a stored timestamp against now
  has the same trap: ask what writes that field, and if the answer is "a user
  action", the field goes stale the moment they stop acting.
- The applicants directory is grouped on read, not stored. `GET
  /companies/{id}/applicants` walks `CompanyIndex` for the account's postings
  and `JobIndex` under each, then groups by `applicantId`, the same way
  `company_analytics` does and for the reason SRS 4.6 records. There is no
  person record behind an applicant beyond their Users row, so "the same
  person" means the same `applicantId` and nothing more. The profiles behind a
  page of rows are read with `dynamo.get_users`, a BatchGetItem, rather than one
  GetItem each; `_pipeline_row` takes the same batch so a board costs one read
  rather than one per card.
- How far somebody got is not where their newest application sits.
  `_furthest` ranks the five live stages and puts the three endings under all of
  them, so rejected on one posting and interviewing on another reads as
  interviewing. With nothing live it reports the ending the applicant chose over
  the one the company did.
- Deployment settings come from CDK context. Nothing is edited in source to
  deploy.

## Writing conventions

`docs/writing-conventions.md` governs every document, comment and piece of UI
copy. The two that get broken most often: no em dashes anywhere, and never frame
a feature against an alternative that only ever existed in a chat.

## The harness

`frontend/.harness` runs the whole SPA against fakes with no network. One rule
holds it together: every company route is answered from the same `applications`
array in `pipelineFake.ts`. Analytics used to be pre-seeded in `seed.ts` with an
empty funnel and a total that matched no board, so the overview said nothing was
waiting while the pipeline underneath it was full. A harness that can show two
screens agreeing when the real system has them disagreeing is worse than none,
so nothing company-facing is seeded with numbers of its own any more.

## Immediate next step

The frontend is hosted on Amplify Hosting, in a friend's AWS account rather
than 400294419066, at `https://main.dshlqks1zd51k.amplifyapp.com`, built from
`main` on GitHub. That origin is in `allowedOrigins` in `cdk.json` next to
localhost; a recreated Amplify app gets a new id, and the backend refuses it
until the new URL replaces the old one there and both stacks are redeployed.
The Amplify app needs `AMPLIFY_MONOREPO_APP_ROOT=frontend` and the five `VITE_`
variables, and a build only picks up a variable that was set before it ran.

Open items:

- **Google sign-in depends on `cdk.json`.** `googleClientId` and
  `googleClientSecretArn` live there now. Before that they were passed as `-c`
  flags on one deploy, and every later deploy that left the flags off removed
  the Google provider from the user pool without any error; it happened twice
  on 2026-10-08. A `cdk diff` that shows `GoogleProvider` being destroyed is that.

The presentation deck and the Lucidchart prompts for the architecture diagrams
(`docs/diagrams/lucidchart-prompts.md`) are done.

## Where first deploy problems are expected

- **The pre token generation trigger.** The claims override shape is fiddly and a
  mistake there means every request is a 403 with nothing obviously wrong in the
  logs. Check `src/handlers/identity_service/handler.py` first if that happens.
- **Presigned PUT uploads.** If the browser sends a `Content-Type` that differs
  from the one the URL was signed with, S3 rejects it and it reads like a
  permissions problem.
- **SES in sandbox mode.** Anything to an unverified address fails silently and
  looks like the notification pipeline is broken when it is not. Verify the
  sender and any test recipient first.
- **Google federation.** Needs the Google console work before it can be tested at
  all. The stack skips the provider when the context values are empty, so a first
  deploy works without it.
- **The S3 bucket name** includes the account id but the Cognito domain prefix
  does not, so the domain prefix is the one that can collide globally.

## Manual steps after the first deploy

- Amplify Hosting is connected to the frontend repository by hand through the
  console. It must not be moved into CDK.
- Admin accounts are created in the Cognito console and added to the `Admins`
  group. Nothing in the code can write that group.
- Every verified company must follow the SNS confirmation link before alerts
  reach its inbox. The notification centre record is written either way.

## Still to do beyond the backend

- Remaining Appendix D diagrams: class, sequence, state machine, activity,
  deployment, component. The use case diagram, the ER diagram and data flow
  diagrams at levels 0, 1 and 2 are done and were delivered as SVG and PNG.
- One open question left on the table: whether an admin should be able to suspend
  an applicant account, and whether an admin should be able to edit the content of
  a posting rather than only close it. Both are currently out of scope.

## A note on the frontend contract

The sign up form must write `custom:accountType` as either `individual` or
`company`. The identity trigger reads it to decide the group, and anything it
does not recognise becomes an applicant. `frontend/src/auth/authApi.ts`'s
`signUpApplicant` already does this for the applicant side, always explicitly,
never inferred.
