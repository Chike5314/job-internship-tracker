# Consent and AI scoring requirement audit

## Requirement trace

FR-2.11 in `SRS.md` 1255 asks applicants to control company discoverability, talent-partner representation and application AI scoring separately. The profile stores these as `consents.discoverable`, `consents.representedByPartner` and `consents.aiScoring`; all default to false. The update endpoint accepts only these keys and writes only supplied keys. Each update records its timestamp.

FR-18.6 in `SRS.md` 1666 asks applicants to opt out of AI scoring, see applications unscored, and keep normal application handling. The consent endpoint removes stored score fields from the applicant's application rows. Submission reads the consent and only assigns `PENDING` when scoring is enabled. Application records and pipeline actions remain available.

## Implemented paths

- `src/handlers/auth_service/handler.py`: consent field definitions, defaults, timestamps, PATCH validation, and score removal.
- `src/handlers/application_service/handler.py`: submission consent read and application views with optional score state.
- `src/handlers/jobs_service/handler.py`: recruiter pipeline score fields.
- `frontend/src/features/profile/ProfilePage.tsx`: three independent controls.
- `frontend/src/features/profile/ConsentToggle.tsx`: per-field update through the profile API mutation.
- `frontend/src/features/company/PipelineCard.tsx` and `ApplicationDrawer.tsx`: optional score display, with absent score presented as Unscored.
- `tests/test_integration_consents.py`: independent updates, timestamps, unauthorized target rejection, and score removal while retaining the pipeline row.

## Outstanding requirement work

The repository has no AI scoring computation, enqueue path, or scoring worker. `PENDING` is a state marker only. The existing partner service contains registration and verification routes, but no roster or candidate presentation routes. The jobs service has postings and a company applicants directory built from applications, but no applicant discovery search. Therefore scoring completion and consent enforcement on those absent search and representation flows cannot be demonstrated by this implementation. FR-2.11 and FR-18.6 must remain open until those product paths exist and have tests, including an in-flight scorer consent check.

The users table is schemaless DynamoDB. Consent keys live in the profile map, so no relational migration or fixed DynamoDB column schema applies.
