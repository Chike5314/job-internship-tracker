# Architecture

How Offerline fits together, in the order a new developer needs it. The SRS
(Section 7) is the authority. This page is the short version, and it says which
parts are built and which are planned.

## The system at a glance

```mermaid
flowchart LR
  browser["Browser<br/>React SPA on Amplify"]
  cognito["Cognito<br/>user pool, Google sign in"]
  apigw["API Gateway<br/>REST, Cognito authorizer"]
  fns["Lambda functions<br/>one per business domain"]
  ddb[("DynamoDB<br/>one table per entity")]
  s3[("S3<br/>documents bucket")]
  sqs["SQS<br/>submission queue + DLQ"]
  stream["DynamoDB stream<br/>Applications"]
  notif["notification_service"]
  ses["SES<br/>applicant email"]
  sns["SNS<br/>recruiter alerts"]
  ai["ai_service (Phase 1)<br/>Bedrock, Textract"]

  browser -->|sign in| cognito
  browser -->|HTTPS + JWT| apigw
  browser -->|presigned PUT/GET| s3
  apigw --> fns
  fns --> ddb
  fns --> sqs
  sqs --> fns
  ddb --> stream --> notif
  notif --> ses
  notif --> sns
  fns -.->|analysis queue| ai
  ai --> ddb
```

## Two accounts

The backend lives in AWS account `400294419066`, region `us-east-1`. The frontend is
hosted by Amplify in a separate account, which is why the backend's allowed origins
in `cdk.json` name the Amplify domain.

## CDK stacks

| Stack | File | Holds | Status |
|---|---|---|---|
| `jiat-dev-persistence` | `infrastructure/persistence_stack.py` | DynamoDB tables, documents bucket, Cognito user pool and groups, the identity trigger | Built. Phase 1 adds tables and the Companies group. |
| `jiat-dev-application` | `infrastructure/application_stack.py` | Lambda functions, REST API, queues, topics, scheduled rules | Built. Later phases add functions and a WebSocket API. |
| `jiat-dev-ai` | `infrastructure/ai_stack.py` | `ai_service`, analysis queue, its DLQ and an alarm on the DLQ, Bedrock and Textract permissions | Queue, DLQ and alarm built (SCRUM-23). Bedrock: one model from `bedrockModelId` in `cdk.json` (default `us.anthropic.claude-haiku-5-5`). Textract: CVs under `cvs/` only. Off switch to come. |

The stacks are split by whether a resource holds data that cannot be recreated.
Everything in the persistence stack is retained outside development, and the
application stack can be destroyed and redeployed safely. The dependency runs one
way: persistence, then AI and application.

## Lambda functions

| Function | Folder | Responsibility | Since |
|---|---|---|---|
| auth_service | `src/handlers/auth_service/` | Profile, CV library, consents | Version 1 |
| company_service | `src/handlers/company_service/` | Companies, admin moderation and onboarding | Version 1 |
| jobs_service | `src/handlers/jobs_service/` | Postings, pipeline, analytics, applicants directory, bulk actions | Version 1 |
| application_service | `src/handlers/application_service/` | Submission, amendment, status, interviews | Version 1 |
| notification_service | `src/handlers/notification_service/` | Notification centre and the Applications stream consumer | Version 1 |
| processor_service | `src/handlers/processor_service/` | Submission queue consumer and scheduled sweeps | Version 1 |
| identity_service | `src/handlers/identity_service/` | Cognito triggers that place an account in its group | Version 1 |
| verification_service | (to create) | Verification documents and the admin queue | Phase 1 |
| ai_service | `src/handlers/ai_service/` | Analysis queue consumer: CV parsing, match scores, fraud scan, recommendations | Phase 1 |
| messaging, placement, partner, community | (to create) | Later phases | Phases 2 to 4 |

A handler dispatches through the small router in `src/common/router.py`. Shared
code lives in `src/common/`: caller identity (`auth.py`), the error contract
(`errors.py`), response shapes (`responses.py`), the status model
(`state_machine.py`), table helpers (`dynamo.py`), S3 keys and presigned URLs
(`storage.py`), and validation (`validation.py`).

## Data

DynamoDB, on demand billing, one table per core entity. Version 1 has five tables:
Users, Companies, Jobs, Applications and Notifications. Version 2 brings the total
to nineteen. SRS Section 4 lists every table, its keys and its indexes, and
Section 4.18 justifies each index. Applications has a stream. Notifications has a
TTL. The interview calendar is a sparse index that rows enter and leave by
themselves.

## Access control

Four user classes: Applicant, Company team member, Recruitment partner and Admin.
Cognito groups carry the class. Version 1 has `Applicants`, `Recruiters` and
`Admins`. Phase 1 renames `Recruiters` to `Companies` (SCRUM-16 and SCRUM-26) and
the partner phase adds `RecruitmentPartners`. The identity trigger reads `custom:accountType` at sign up and writes the
group into the token. Routes behind the Cognito authorizer receive the caller's
claims. Public routes, such as browsing postings, receive none, so a handler that
needs its caller can never sit on a public route.

## The three flows to know

**Document upload.** The browser asks the API for a presigned URL, uploads straight
to S3, and sends the key with the application. No file passes through Lambda.

**Application submission.** `application_service` validates the payload against the
posting's `documentRequirements`, writes the application as SUBMITTED, queues a
message and returns. `processor_service` consumes the queue. Three failures send
the message to the dead letter queue and the applicant's submission is kept.

**Status change.** A conditional write appends to `statusHistory` and updates the
status. The Applications stream drives `notification_service`, which emails the
applicant, so a failed email never undoes the change.

## AI design (Phase 1 onward)

`ai_service` parses CVs, scores matches, scans postings and, from Phase 2, ranks
recommendations. It runs behind its own queue, so a slow or failing model never
blocks a workflow. A context flag switches AI off and every feature keeps working
with scores shown as pending. Results are labelled as AI suggestions, carry the
model and prompt version, and never change a status. The model sees the posting and
the parsed CV without name, gender, age, photo or school.

## Frontend

`frontend/src/` is split into `features/` (applicant, company, admin, auth,
notifications and others), `api/` (one module per area of the REST API), `auth/`,
`ui/` (shared components), `lib/` and `styles/`. Design tokens come from
`docs/brand/tokens.json`. Amplify Hosting builds the app from `main`.

## Where new code goes

| You are adding | It goes in |
|---|---|
| A stack | `infrastructure/<name>_stack.py`, wired in `app.py` |
| A route | `infrastructure/application_stack.py` and the handler's router |
| A domain function | `src/handlers/<name>_service/handler.py` |
| Shared code for several functions | `src/common/` |
| A table | `infrastructure/persistence_stack.py` |
| A screen | `frontend/src/features/<area>/` |
| A frontend API call | `frontend/src/api/` (and the route must exist, see `tests/test_route_surface.py`) |
| A test | `tests/`, beside the layer it covers |
