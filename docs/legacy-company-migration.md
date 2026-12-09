# Legacy company migration runbook

## Status and scope

The migration command is implemented in
[`scripts/migrate_legacy_companies.py`](../scripts/migrate_legacy_companies.py).
Synthetic tests cover dry-run, apply, rollback and repeat execution. A
production-shaped dry-run against a sanitized snapshot is still required before
any production migration. No production migration has been run.

The command copies every row from the legacy `Companies` table to
`Organisations`, preserving `companyId` as both the new `organisationId` and
the compatibility identifier. For companies registered before version 2.0,
the original login becomes the first active `OWNER`. Existing verification
statuses, job rows and application rows remain unchanged. Every Cognito user in
`Recruiters` is added to `Companies` and removed from `Recruiters`.

The UTC `createdAt` cutoff is an operator decision because the SRS does not
define a timestamp boundary. The default library cutoff is
`2026-11-17T00:00:00Z`, the version 2.0 release boundary used by the project.
The CLI requires `--v1-cutoff`; confirm the value against the snapshot before
running either mode.

## Preconditions

1. Use an isolated validation account with a sanitized production-shaped copy.
   Preserve the relationship between each legacy `companyId` and the matching
   Cognito `sub`. Remove applicant personal data, credentials, CV contents and
   verification document contents. Keep stable pseudonymous IDs and timestamps
   so integrity and cutoff checks remain meaningful.
2. Deploy the persistence stack first. It creates `Organisations` and
   `Companies`, and retains the empty `Recruiters` Cognito group for the
   rollback window.
3. Keep the company-facing API, company sign-ups, team invitations and other
   writes paused for the complete apply and application-stack deployment
   window. The persistence stack updates the identity trigger before the
   application stack has switched to `Companies` authorization.
4. Confirm DynamoDB point-in-time recovery is enabled and record the exact
   source table names, target table names, user pool ID, AWS account and region.
5. Preserve every JSON report and command log with the change record.

For the development stack, resource names use the `jiat-dev` prefix:

| Resource | Name |
| --- | --- |
| Companies table | `jiat-dev-companies` |
| Organisations table | `jiat-dev-organisations` |
| Members table | `jiat-dev-members` |
| Jobs table | `jiat-dev-jobs` |
| Applications table | `jiat-dev-applications` |
| Region | `us-east-1` |

Confirm these values from the target account before running the command. Do not
use development names for another stage.

## Deploy order

Run the staged rollout during the approved maintenance window:

```bash
npx aws-cdk@2 diff jiat-dev-persistence
npx aws-cdk@2 deploy --exclusively jiat-dev-persistence
```

Confirm that the diff creates `OrganisationsTable` and the `Companies` group,
and retains `Recruiters`. The runtime application stack is deployed only after
the migration passes verification:

```bash
npx aws-cdk@2 diff jiat-dev-application
npx aws-cdk@2 deploy jiat-dev-application
```

Keep company traffic paused until both stacks are deployed. After deployment,
ask company users to sign out and sign in again so Cognito issues tokens with
the `Companies` claim. Keep the empty `Recruiters` group during the rollback
window.

## Dry-run

Set `USER_POOL_ID` to the isolated validation pool and confirm the cutoff:

```bash
export USER_POOL_ID="<isolated-user-pool-id>"
export V1_CUTOFF="2026-11-17T00:00:00Z"

python scripts/migrate_legacy_companies.py \
  --region us-east-1 \
  --user-pool-id "$USER_POOL_ID" \
  --companies-table jiat-dev-companies \
  --organisations-table jiat-dev-organisations \
  --members-table jiat-dev-members \
  --jobs-table jiat-dev-jobs \
  --applications-table jiat-dev-applications \
  --v1-cutoff "$V1_CUTOFF" \
  --dry-run \
  --report-file migration-dry-run.json
```

Dry-run performs consistent paginated reads and writes nothing. It reports
`READY` only when preflight finds no invalid IDs, conflicting target
organisations, missing company owners, group anomalies or orphaned links.
Review the report and confirm:

- The v1 company IDs and first Owner IDs are correct.
- `companyId` values match the `organisationId` values that will be created.
- Verification statuses are preserved exactly.
- Every posting maps to an existing company, and every application maps to an
  existing posting with the same `companyId`.
- Before and projected-after posting IDs, application IDs and relationship
  maps match.
- All Recruiters usernames appear in the projected Companies group membership,
  and the projected Recruiters group is empty.
- Every reported count and ID matches the sanitized snapshot inventory.
- Compare `before.counts.activeOwnerMemberships` and
  `after.counts.activeOwnerMemberships` with the member-table inventory. The
  projected count includes each missing legacy Owner that will be added.

Do not proceed if the report status is `BLOCKED`, the cutoff is uncertain, or
any expected count or identifier differs.

## Apply

Apply is allowed only after the sanitized snapshot dry-run has been reviewed
and approved. Pause company registration, team membership changes and company
API writes. The explicit `--confirm-quiesced` flag records this operational
precondition:

```bash
python scripts/migrate_legacy_companies.py \
  --region us-east-1 \
  --user-pool-id "$USER_POOL_ID" \
  --companies-table jiat-dev-companies \
  --organisations-table jiat-dev-organisations \
  --members-table jiat-dev-members \
  --jobs-table jiat-dev-jobs \
  --applications-table jiat-dev-applications \
  --v1-cutoff "$V1_CUTOFF" \
  --apply \
  --confirm-quiesced \
  --report-file migration-apply.json
```

The process creates each organisation and missing first Owner together in one
DynamoDB transaction, then migrates Cognito group memberships. It verifies
company source rows, organisation IDs, owner memberships, posting and
application snapshots, links and group membership before returning
`COMMITTED`. The report records before and after counts, IDs and relationships.
Do not resume traffic unless status is `COMMITTED` and the report passes the
checks above.

The migration does not rewrite job or application rows. Their existing
`companyId` values continue to identify the same company after migration.

## Failure handling and rollback

DynamoDB and Cognito do not share a transaction boundary. The script commits
each organisation and missing Owner together in a DynamoDB transaction, then
uses compensating rollback if a later group change or verification fails.
Rollback deletes only rows carrying that run's `migrationRunId`, and restores
each affected user's original `Recruiters` and `Companies` group membership.
The error includes the migration run ID and any rollback failures.

If the command reports a failed run:

1. Keep company traffic paused.
2. Read the run ID and rollback result from the command output. If rollback
   reports failures, do not rerun the migration.
3. Inspect only records whose `migrationRunId` equals that run ID. Confirm that
   source Companies, Jobs and Applications rows are unchanged.
4. Restore the original Cognito group membership from the saved report's
   `before.ids.recruiterUsernames` and
   `before.ids.companiesGroupUsernames` lists.
5. Remove only the new organisation and Owner rows marked with that run ID if
   rollback did not remove them. Preserve any row without the exact run marker.
6. Re-run dry-run and compare its full report with the saved pre-apply report
   before deciding whether to retry.

If a committed migration needs to be reversed during the rollback window, pause
traffic, deploy the previous application version, restore group memberships
using the saved report, and remove only that run's marked organisation and
Owner rows. Keep `Recruiters` provisioned until the rollback decision is
complete. Escalate any mismatch to the data owner before resuming service.

## Final sign-off

The development fixture verifies multiple legacy companies with `VERIFIED`,
`PENDING_VERIFICATION` and `REJECTED` statuses, a pre-existing Owner row,
several Recruiters users, multiple postings and applications, dry-run without
writes, live apply, route access after group migration, rollback after a
simulated Cognito failure, and an idempotent second run.

Final zero-loss sign-off requires a successful dry-run report from the
sanitized production-shaped snapshot. Synthetic tests alone do not satisfy
that release gate.
