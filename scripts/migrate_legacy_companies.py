#!/usr/bin/env python3
"""Migrate company records and company-group users to Organisations and Companies."""

import argparse
import json
import logging
import sys
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import boto3
from boto3.dynamodb.types import TypeSerializer
from boto3.dynamodb.conditions import Attr

V2_CUTOFF = datetime(2026, 11, 17, tzinfo=timezone.utc)
LEGACY_GROUP = "Recruiters"
COMPANY_GROUP = "Companies"
OWNER = "OWNER"
ACTIVE = "ACTIVE"

logger = logging.getLogger("offerline.migrate_legacy_companies")


class MigrationError(RuntimeError):
    pass


def scan_all(table) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    request: Dict[str, Any] = {"ConsistentRead": True}
    while True:
        page = table.scan(**request)
        items.extend(page.get("Items", []))
        next_key = page.get("LastEvaluatedKey")
        if not next_key:
            return items
        request["ExclusiveStartKey"] = next_key


def list_group_users(client, user_pool_id: str, group_name: str) -> List[Dict[str, Any]]:
    users: List[Dict[str, Any]] = []
    request: Dict[str, Any] = {"UserPoolId": user_pool_id, "GroupName": group_name}
    while True:
        page = client.list_users_in_group(**request)
        users.extend(page.get("Users", []))
        next_token = page.get("NextToken")
        if not next_token:
            return users
        request["NextToken"] = next_token


def user_attribute(user: Dict[str, Any], name: str) -> str:
    for attribute in user.get("Attributes", []):
        if attribute.get("Name") == name:
            return str(attribute.get("Value", ""))
    return ""


def _utc_datetime(value: Any) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("createdAt is missing")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _is_v1(company: Dict[str, Any], cutoff: datetime) -> bool:
    return _utc_datetime(company.get("createdAt")) < cutoff


def _record_index(
    items: Iterable[Dict[str, Any]], key_name: str, label: str, issues: List[str]
) -> Dict[str, Dict[str, Any]]:
    result: Dict[str, Dict[str, Any]] = {}
    for item in items:
        key = str(item.get(key_name, ""))
        if not key:
            issues.append(f"{label} row has no {key_name}.")
        elif key in result:
            issues.append(f"{label} contains duplicate {key_name} {key}.")
        else:
            result[key] = item
    return result


def _same_record(actual: Dict[str, Any], expected: Dict[str, Any]) -> bool:
    ignored = {"migrationRunId", "migratedAt", "migrationSource"}
    return all(
        actual.get(key) == value
        for key, value in expected.items()
        if key not in ignored
    )


def _snapshot(items: Sequence[Dict[str, Any]], key_name: str) -> Dict[str, Dict[str, Any]]:
    return {str(item.get(key_name, "")): deepcopy(item) for item in items}


def build_plan(
    *,
    companies: Sequence[Dict[str, Any]],
    organisations: Sequence[Dict[str, Any]],
    members: Sequence[Dict[str, Any]],
    postings: Sequence[Dict[str, Any]],
    applications: Sequence[Dict[str, Any]],
    recruiter_users: Sequence[Dict[str, Any]],
    company_users: Sequence[Dict[str, Any]],
    run_id: str,
    migrated_at: str,
    v1_cutoff: datetime,
) -> Dict[str, Any]:
    issues: List[str] = []
    company_by_id = _record_index(companies, "companyId", "Companies", issues)
    organisation_by_id = _record_index(
        organisations, "organisationId", "Organisations", issues
    )
    posting_by_id = _record_index(postings, "jobId", "Jobs", issues)
    application_by_id = _record_index(
        applications, "applicationId", "Applications", issues
    )
    member_by_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
    members_by_company: Dict[str, List[Dict[str, Any]]] = {}
    members_by_user: Dict[str, List[Dict[str, Any]]] = {}
    for member in members:
        company_id = str(member.get("companyId", ""))
        user_id = str(member.get("userId", ""))
        if not company_id or not user_id:
            issues.append("Members row is missing companyId or userId.")
            continue
        key = (company_id, user_id)
        if key in member_by_key:
            issues.append(f"Members contains duplicate key {company_id}/{user_id}.")
            continue
        member_by_key[key] = member
        members_by_company.setdefault(company_id, []).append(member)
        members_by_user.setdefault(user_id, []).append(member)

    recruiter_by_username: Dict[str, Dict[str, str]] = {}
    for user in recruiter_users:
        username = str(user.get("Username", ""))
        user_id = user_attribute(user, "sub")
        if not username or not user_id:
            issues.append("Recruiters group contains an account without Username or sub.")
            continue
        recruiter_by_username[username] = {"userId": user_id}

    companies_group_by_username: Dict[str, str] = {}
    for user in company_users:
        username = str(user.get("Username", ""))
        user_id = user_attribute(user, "sub")
        if username and user_id:
            companies_group_by_username[username] = user_id

    v1_company_ids: List[str] = []
    organisations_to_create: Dict[str, Dict[str, Any]] = {}
    organisations_matched: List[str] = []
    owner_items_to_create: List[Dict[str, Any]] = []
    owners_matched: List[str] = []
    first_owners: Dict[str, str] = {}

    for company_id, company in company_by_id.items():
        try:
            is_v1 = _is_v1(company, v1_cutoff)
        except ValueError as error:
            issues.append(f"Company {company_id} cannot be classified: {error}.")
            continue

        active_owners = sorted(
            (
                member
                for member in members_by_company.get(company_id, [])
                if member.get("status") == ACTIVE and member.get("role") == OWNER
            ),
            key=lambda member: str(member.get("joinedAt", "")),
        )
        if is_v1:
            v1_company_ids.append(company_id)
            owner_id = company_id
            existing_owner = member_by_key.get((company_id, owner_id))
            if existing_owner:
                if (
                    existing_owner.get("status") != ACTIVE
                    or existing_owner.get("role") != OWNER
                ):
                    issues.append(
                        f"Legacy owner {owner_id} has a non-active or non-Owner membership "
                        f"for company {company_id}."
                    )
                else:
                    owners_matched.append(owner_id)
            else:
                owner_items_to_create.append(
                    {
                        "companyId": company_id,
                        "userId": owner_id,
                        "role": OWNER,
                        "status": ACTIVE,
                        "invitedEmail": company.get("contactEmail", ""),
                        "invitedBy": owner_id,
                        "joinedAt": migrated_at,
                        "migrationRunId": run_id,
                    }
                )
        elif active_owners:
            owner_id = str(active_owners[0]["userId"])
        else:
            issues.append(f"Non-v1 company {company_id} has no active Owner membership.")
            continue

        first_owners[company_id] = owner_id
        expected = deepcopy(company)
        expected["companyId"] = company_id
        expected["organisationId"] = company_id
        expected["firstOwnerUserId"] = owner_id
        existing = organisation_by_id.get(company_id)
        if existing is None:
            expected["migrationRunId"] = run_id
            expected["migrationSource"] = "COMPANIES_TABLE"
            expected["migratedAt"] = migrated_at
            organisations_to_create[company_id] = expected
        elif _same_record(existing, expected):
            organisations_matched.append(company_id)
        else:
            issues.append(
                f"Organisation {company_id} conflicts with its Companies source record."
            )

    for job_id, posting in posting_by_id.items():
        company_id = str(posting.get("companyId", ""))
        if company_id not in company_by_id:
            issues.append(f"Posting {job_id} refers to missing company {company_id}.")

    for application_id, application in application_by_id.items():
        job_id = str(application.get("jobId", ""))
        company_id = str(application.get("companyId", ""))
        posting = posting_by_id.get(job_id)
        if not posting:
            issues.append(f"Application {application_id} refers to missing posting {job_id}.")
        elif str(posting.get("companyId", "")) != company_id:
            issues.append(
                f"Application {application_id} companyId does not match posting {job_id}."
            )
        if company_id not in company_by_id:
            issues.append(f"Application {application_id} refers to missing company {company_id}.")

    group_users_to_move: List[str] = []
    company_users_with_legacy_group: List[str] = []
    for username, identity in recruiter_by_username.items():
        user_id = identity["userId"]
        memberships = [
            member
            for member in members_by_user.get(user_id, [])
            if member.get("status") == ACTIVE
        ]
        if not memberships and user_id not in v1_company_ids:
            issues.append(
                f"Recruiters account {username} ({user_id}) has no active company membership."
            )
        if username in companies_group_by_username:
            company_users_with_legacy_group.append(username)
        else:
            group_users_to_move.append(username)

    for company_id in v1_company_ids:
        owner_id = company_id
        owner_is_grouped = any(
            identity["userId"] == owner_id for identity in recruiter_by_username.values()
        ) or any(user_id == owner_id for user_id in companies_group_by_username.values())
        if not owner_is_grouped:
            issues.append(
                f"Legacy owner {owner_id} is in neither the Recruiters nor Companies group."
            )

    postings_by_company: Dict[str, List[str]] = {}
    applications_by_posting: Dict[str, List[str]] = {}
    for posting in postings:
        postings_by_company.setdefault(str(posting.get("companyId", "")), []).append(
            str(posting.get("jobId", ""))
        )
    for application in applications:
        applications_by_posting.setdefault(str(application.get("jobId", "")), []).append(
            str(application.get("applicationId", ""))
        )

    projected_member_keys = {
        f"{company_id}/{user_id}" for company_id, user_id in member_by_key
    } | {
        f"{item['companyId']}/{item['userId']}" for item in owner_items_to_create
    }
    owner_membership_count = sum(
        1 for member in members if member.get("status") == ACTIVE and member.get("role") == OWNER
    )
    report = {
        "status": "READY" if not issues else "BLOCKED",
        "issues": issues,
        "v1Cutoff": v1_cutoff.isoformat(),
        "before": {
            "counts": {
                "companies": len(companies),
                "organisations": len(organisations),
                "members": len(members),
                "activeOwnerMemberships": owner_membership_count,
                "postings": len(postings),
                "applications": len(applications),
                "recruitersGroupUsers": len(recruiter_users),
                "companiesGroupUsers": len(company_users),
            },
            "ids": {
                "companyIds": sorted(company_by_id),
                "organisationIds": sorted(organisation_by_id),
                "postingIds": sorted(posting_by_id),
                "applicationIds": sorted(application_by_id),
                "memberKeys": sorted(
                    f"{company_id}/{user_id}" for company_id, user_id in member_by_key
                ),
                "recruiterUsernames": sorted(recruiter_by_username),
                "companiesGroupUsernames": sorted(companies_group_by_username),
            },
            "relationships": {
                "postingsByCompany": {
                    company_id: sorted(ids)
                    for company_id, ids in sorted(postings_by_company.items())
                },
                "applicationsByPosting": {
                    job_id: sorted(ids)
                    for job_id, ids in sorted(applications_by_posting.items())
                },
            },
        },
        "counts": {
            "v1CompaniesFound": len(v1_company_ids),
            "organisationsCreated": len(organisations_to_create),
            "organisationsMatched": len(organisations_matched),
            "ownersAssigned": len(v1_company_ids),
            "ownersCreated": len(owner_items_to_create),
            "ownersMatched": len(owners_matched),
            "recruitersToCompaniesGroupUpdates": len(recruiter_by_username),
            "postingsPreserved": len(posting_by_id),
            "applicationsPreserved": len(application_by_id),
        },
        "ids": {
            "v1CompanyIds": sorted(v1_company_ids),
            "organisationIdsToCreate": sorted(organisations_to_create),
            "organisationIdsMatched": sorted(organisations_matched),
            "ownerUserIds": sorted(first_owners.values()),
            "postingIds": sorted(posting_by_id),
            "applicationIds": sorted(application_by_id),
            "recruiterUsernamesToMove": sorted(recruiter_by_username),
            "companiesGroupAlreadyAssigned": sorted(company_users_with_legacy_group),
            "companiesGroupAssignmentsNeeded": sorted(group_users_to_move),
        },
        "after": {
            "counts": {
                "companies": len(companies),
                "organisations": len(organisation_by_id) + len(organisations_to_create),
                "members": len(projected_member_keys),
                "activeOwnerMemberships": owner_membership_count + len(owner_items_to_create),
                "recruitersGroupUsers": 0,
                "companiesGroupUsers": len(company_users) + len(group_users_to_move),
                "postings": len(postings),
                "applications": len(applications),
            },
            "ids": {
                "companyIds": sorted(company_by_id),
                "organisationIds": sorted(
                    set(organisation_by_id) | set(organisations_to_create)
                ),
                "memberKeys": sorted(projected_member_keys),
                "postingIds": sorted(posting_by_id),
                "applicationIds": sorted(application_by_id),
                "recruiterUsernames": [],
                "companiesGroupUsernames": sorted(
                    set(companies_group_by_username) | set(recruiter_by_username)
                ),
            },
            "relationships": {
                "postingsByCompany": {
                    company_id: sorted(ids)
                    for company_id, ids in sorted(postings_by_company.items())
                },
                "applicationsByPosting": {
                    job_id: sorted(ids)
                    for job_id, ids in sorted(applications_by_posting.items())
                },
            },
        },
        "_organisationsToCreate": organisations_to_create,
        "_ownerItemsToCreate": owner_items_to_create,
        "_groupUsersToMove": group_users_to_move,
        "_groupUsersToRemove": sorted(recruiter_by_username),
        "_sourceSnapshots": {
            "companies": _snapshot(companies, "companyId"),
            "postings": _snapshot(postings, "jobId"),
            "applications": _snapshot(applications, "applicationId"),
        },
    }
    return report


def _read_world(
    *,
    companies_table,
    organisations_table,
    members_table,
    jobs_table,
    applications_table,
    cognito_client,
    user_pool_id: str,
) -> Dict[str, List[Dict[str, Any]]]:
    return {
        "companies": scan_all(companies_table),
        "organisations": scan_all(organisations_table),
        "members": scan_all(members_table),
        "postings": scan_all(jobs_table),
        "applications": scan_all(applications_table),
        "recruiter_users": list_group_users(cognito_client, user_pool_id, LEGACY_GROUP),
        "company_users": list_group_users(cognito_client, user_pool_id, COMPANY_GROUP),
    }


def _serialise_item(item: Dict[str, Any]) -> Dict[str, Any]:
    serializer = TypeSerializer()
    return {key: serializer.serialize(value) for key, value in item.items()}


def _add_organisation_and_owner(
    dynamodb_client,
    organisations_table,
    members_table,
    organisation: Optional[Dict[str, Any]],
    owner: Optional[Dict[str, Any]],
) -> None:
    actions = []
    if organisation is not None:
        actions.append(
            {
                "Put": {
                    "TableName": organisations_table.name,
                    "Item": _serialise_item(organisation),
                    "ConditionExpression": "attribute_not_exists(organisationId)",
                }
            }
        )
    if owner is not None:
        actions.append(
            {
                "Put": {
                    "TableName": members_table.name,
                    "Item": _serialise_item(owner),
                    "ConditionExpression": (
                        "attribute_not_exists(companyId) AND attribute_not_exists(userId)"
                    ),
                }
            }
        )
    if actions:
        dynamodb_client.transact_write_items(TransactItems=actions)


def _rollback(
    *,
    organisations_table,
    members_table,
    cognito_client,
    user_pool_id: str,
    run_id: str,
    created_organisation_ids: Sequence[str],
    created_owner_keys: Sequence[Tuple[str, str]],
    original_group_memberships: Dict[str, Tuple[bool, bool]],
) -> List[str]:
    failures: List[str] = []
    for username, (was_recruiter, was_company) in original_group_memberships.items():
        try:
            current = {
                group["GroupName"]
                for group in cognito_client.admin_list_groups_for_user(
                    UserPoolId=user_pool_id, Username=username
                ).get("Groups", [])
            }
            if was_recruiter and LEGACY_GROUP not in current:
                cognito_client.admin_add_user_to_group(
                    UserPoolId=user_pool_id,
                    Username=username,
                    GroupName=LEGACY_GROUP,
                )
            elif not was_recruiter and LEGACY_GROUP in current:
                cognito_client.admin_remove_user_from_group(
                    UserPoolId=user_pool_id,
                    Username=username,
                    GroupName=LEGACY_GROUP,
                )
            if was_company and COMPANY_GROUP not in current:
                cognito_client.admin_add_user_to_group(
                    UserPoolId=user_pool_id,
                    Username=username,
                    GroupName=COMPANY_GROUP,
                )
            elif not was_company and COMPANY_GROUP in current:
                cognito_client.admin_remove_user_from_group(
                    UserPoolId=user_pool_id,
                    Username=username,
                    GroupName=COMPANY_GROUP,
                )
        except Exception as error:
            failures.append(f"Could not restore Cognito groups for {username}: {error}")

    try:
        discovered_owner_keys = {
            (str(item.get("companyId", "")), str(item.get("userId", "")))
            for item in scan_all(members_table)
            if item.get("migrationRunId") == run_id
        }
    except Exception as error:
        failures.append(f"Could not discover Owner memberships for rollback: {error}")
        discovered_owner_keys = set()
    for company_id, user_id in reversed(
        list(set(created_owner_keys) | discovered_owner_keys)
    ):
        try:
            members_table.delete_item(
                Key={"companyId": company_id, "userId": user_id},
                ConditionExpression=Attr("migrationRunId").eq(run_id),
            )
        except Exception as error:
            failures.append(
                f"Could not roll back Owner membership {company_id}/{user_id}: {error}"
            )
    try:
        discovered_organisation_ids = {
            str(item.get("organisationId", ""))
            for item in scan_all(organisations_table)
            if item.get("migrationRunId") == run_id
        }
    except Exception as error:
        failures.append(f"Could not discover Organisations for rollback: {error}")
        discovered_organisation_ids = set()
    for organisation_id in reversed(
        list(set(created_organisation_ids) | discovered_organisation_ids)
    ):
        try:
            organisations_table.delete_item(
                Key={"organisationId": organisation_id},
                ConditionExpression=Attr("migrationRunId").eq(run_id),
            )
        except Exception as error:
            failures.append(
                f"Could not roll back Organisation {organisation_id}: {error}"
            )
    return failures


def _public_report(plan: Dict[str, Any]) -> Dict[str, Any]:
    return {
        key: value
        for key, value in plan.items()
        if not key.startswith("_")
    }


def migrate(
    *,
    companies_table,
    organisations_table,
    members_table,
    jobs_table,
    applications_table,
    dynamodb_client,
    cognito_client,
    user_pool_id: str,
    dry_run: bool,
    run_id: Optional[str] = None,
    migrated_at: Optional[str] = None,
    v1_cutoff: datetime = V2_CUTOFF,
) -> Dict[str, Any]:
    run_id = run_id or uuid.uuid4().hex
    migrated_at = migrated_at or datetime.now(timezone.utc).isoformat()
    before = _read_world(
        companies_table=companies_table,
        organisations_table=organisations_table,
        members_table=members_table,
        jobs_table=jobs_table,
        applications_table=applications_table,
        cognito_client=cognito_client,
        user_pool_id=user_pool_id,
    )
    plan = build_plan(
        **before, run_id=run_id, migrated_at=migrated_at, v1_cutoff=v1_cutoff
    )
    plan["runId"] = run_id
    plan["mode"] = "DRY_RUN" if dry_run else "APPLY"
    if plan["issues"] or dry_run:
        return _public_report(plan)

    created_organisation_ids: List[str] = []
    created_owner_keys: List[Tuple[str, str]] = []
    original_groups: Dict[str, Tuple[bool, bool]] = {}
    for user in before["recruiter_users"] + before["company_users"]:
        username = str(user.get("Username", ""))
        if username:
            original_groups[username] = (
                username in {u.get("Username") for u in before["recruiter_users"]},
                username in {u.get("Username") for u in before["company_users"]},
            )

    try:
        owners_by_company = {
            item["companyId"]: item for item in plan["_ownerItemsToCreate"]
        }
        for company_id, organisation in plan["_organisationsToCreate"].items():
            owner = owners_by_company.pop(company_id, None)
            _add_organisation_and_owner(
                dynamodb_client, organisations_table, members_table, organisation, owner
            )
            created_organisation_ids.append(company_id)
            if owner:
                created_owner_keys.append((company_id, owner["userId"]))
        for company_id, owner in owners_by_company.items():
            _add_organisation_and_owner(
                dynamodb_client, organisations_table, members_table, None, owner
            )
            created_owner_keys.append((company_id, owner["userId"]))

        for username in plan["_groupUsersToMove"]:
            cognito_client.admin_add_user_to_group(
                UserPoolId=user_pool_id,
                Username=username,
                GroupName=COMPANY_GROUP,
            )
        for username in plan["_groupUsersToRemove"]:
            cognito_client.admin_remove_user_from_group(
                UserPoolId=user_pool_id,
                Username=username,
                GroupName=LEGACY_GROUP,
            )

        after = _read_world(
            companies_table=companies_table,
            organisations_table=organisations_table,
            members_table=members_table,
            jobs_table=jobs_table,
            applications_table=applications_table,
            cognito_client=cognito_client,
            user_pool_id=user_pool_id,
        )
        after_plan = build_plan(
            **after, run_id=run_id, migrated_at=migrated_at, v1_cutoff=v1_cutoff
        )
        if after_plan["issues"]:
            raise MigrationError("; ".join(after_plan["issues"]))
        if after_plan["counts"]["organisationsCreated"] or after_plan["counts"]["ownersCreated"]:
            raise MigrationError("Post-migration verification found uncreated records.")
        if after_plan["counts"]["recruitersToCompaniesGroupUpdates"]:
            raise MigrationError("Post-migration verification found Recruiters users remaining.")
        before_snapshots = plan["_sourceSnapshots"]
        if before_snapshots["companies"] != _snapshot(after["companies"], "companyId"):
            raise MigrationError("Companies source rows changed during migration.")
        if before_snapshots["postings"] != _snapshot(after["postings"], "jobId"):
            raise MigrationError("Posting rows changed during migration.")
        if before_snapshots["applications"] != _snapshot(
            after["applications"], "applicationId"
        ):
            raise MigrationError("Application rows changed during migration.")

        result = _public_report(plan)
        result["status"] = "COMMITTED"
        result["after"] = {
            "counts": {
                "companies": len(after["companies"]),
                "organisations": len(after["organisations"]),
                "members": len(after["members"]),
                "activeOwnerMemberships": sum(
                    1 for member in after["members"] if member.get("status") == ACTIVE and member.get("role") == OWNER
                ),
                "recruitersGroupUsers": len(after["recruiter_users"]),
                "companiesGroupUsers": len(after["company_users"]),
                "postings": len(after["postings"]),
                "applications": len(after["applications"]),
            },
            "ids": {
                "companyIds": sorted(str(item["companyId"]) for item in after["companies"]),
                "organisationIds": sorted(
                    str(item["organisationId"]) for item in after["organisations"]
                ),
                "memberKeys": sorted(
                    f"{item['companyId']}/{item['userId']}" for item in after["members"]
                ),
                "postingIds": sorted(str(item["jobId"]) for item in after["postings"]),
                "applicationIds": sorted(
                    str(item["applicationId"]) for item in after["applications"]
                ),
                "recruiterUsernames": sorted(
                    str(item["Username"]) for item in after["recruiter_users"]
                ),
                "companiesGroupUsernames": sorted(
                    str(item["Username"]) for item in after["company_users"]
                ),
            },
            "relationships": after_plan["before"]["relationships"],
        }
        return result
    except Exception as error:
        rollback_failures = _rollback(
            organisations_table=organisations_table,
            members_table=members_table,
            cognito_client=cognito_client,
            user_pool_id=user_pool_id,
            run_id=run_id,
            created_organisation_ids=created_organisation_ids,
            created_owner_keys=created_owner_keys,
            original_group_memberships=original_groups,
        )
        detail = f"Migration run {run_id} failed and rollback was attempted: {error}"
        response = getattr(error, "response", {})
        cancellation_reasons = response.get("CancellationReasons", [])
        if cancellation_reasons:
            detail += f" DynamoDB cancellation reasons: {cancellation_reasons}"
        if rollback_failures:
            detail += " Rollback failures: " + "; ".join(rollback_failures)
        raise MigrationError(detail) from error


def _log_counts(report: Dict[str, Any]) -> None:
    counts = report["counts"]
    logger.info(
        "status=%s mode=%s v1_companies=%d organisations_created=%d "
        "organisations_matched=%d owners_assigned=%d owners_created=%d "
        "owners_matched=%d recruiter_to_companies_updates=%d postings_preserved=%d "
        "applications_preserved=%d",
        report["status"],
        report["mode"],
        counts["v1CompaniesFound"],
        counts["organisationsCreated"],
        counts["organisationsMatched"],
        counts["ownersAssigned"],
        counts["ownersCreated"],
        counts["ownersMatched"],
        counts["recruitersToCompaniesGroupUpdates"],
        counts["postingsPreserved"],
        counts["applicationsPreserved"],
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Read and report planned changes without writing. This is the default.",
    )
    mode.add_argument(
        "--apply",
        action="store_true",
        help="Apply the migration after a clean preflight and roll back on mismatch.",
    )
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--user-pool-id", required=True)
    parser.add_argument("--companies-table", required=True)
    parser.add_argument("--organisations-table", required=True)
    parser.add_argument("--members-table", required=True)
    parser.add_argument("--jobs-table", required=True)
    parser.add_argument("--applications-table", required=True)
    parser.add_argument(
        "--v1-cutoff",
        required=True,
        help="UTC timestamp before which a company record is treated as v1.",
    )
    parser.add_argument("--report-file", type=Path)
    parser.add_argument(
        "--confirm-quiesced",
        action="store_true",
        help="Confirm application writes are paused for an --apply run.",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _parser().parse_args(argv)
    if args.apply and not args.confirm_quiesced:
        logger.error("--apply requires --confirm-quiesced.")
        return 2
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        v1_cutoff = _utc_datetime(args.v1_cutoff)
    except ValueError as error:
        logger.error("Invalid --v1-cutoff: %s", error)
        return 2
    dynamodb = boto3.resource("dynamodb", region_name=args.region)
    dynamodb_client = boto3.client("dynamodb", region_name=args.region)
    cognito = boto3.client("cognito-idp", region_name=args.region)
    try:
        report = migrate(
            companies_table=dynamodb.Table(args.companies_table),
            organisations_table=dynamodb.Table(args.organisations_table),
            members_table=dynamodb.Table(args.members_table),
            jobs_table=dynamodb.Table(args.jobs_table),
            applications_table=dynamodb.Table(args.applications_table),
            dynamodb_client=dynamodb_client,
            cognito_client=cognito,
            user_pool_id=args.user_pool_id,
            dry_run=not args.apply,
            v1_cutoff=v1_cutoff,
        )
    except MigrationError as error:
        logger.error("%s", error)
        return 1
    _log_counts(report)
    rendered = json.dumps(report, indent=2, default=str)
    if args.report_file:
        args.report_file.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report["status"] in {"READY", "COMMITTED"} else 1


if __name__ == "__main__":
    sys.exit(main())
