"""Company team membership and FR-15 organisation permissions."""

from typing import Dict, Optional

from boto3.dynamodb.conditions import Key

from common import dynamo
from common.auth import Caller
from common.errors import ForbiddenError
from common.time_utils import now_iso

OWNER = "OWNER"
RECRUITER = "RECRUITER"
VIEWER = "VIEWER"
ACTIVE = "ACTIVE"
REMOVED = "REMOVED"

ROLES = {OWNER, RECRUITER, VIEWER}
WRITE_ROLES = {OWNER, RECRUITER}


def ensure_member(
    company_id: str,
    user_id: str,
    *,
    role: str,
    invited_email: str,
    invited_by: str,
) -> Dict:
    if role not in ROLES:
        raise ValueError("Unknown company team role.")

    existing = dynamo.members().get_item(
        Key={"companyId": company_id, "userId": user_id}
    ).get("Item")
    if existing:
        if existing.get("status") == REMOVED:
            dynamo.members().update_item(
                Key={"companyId": company_id, "userId": user_id},
                UpdateExpression="SET #role = :role, #status = :active, joinedAt = :now",
                ExpressionAttributeNames={"#role": "role", "#status": "status"},
                ExpressionAttributeValues={
                    ":role": role,
                    ":active": ACTIVE,
                    ":now": now_iso(),
                },
            )
            existing = dynamo.members().get_item(
                Key={"companyId": company_id, "userId": user_id}
            ).get("Item")
        return existing or {}

    item = {
        "companyId": company_id,
        "userId": user_id,
        "role": role,
        "status": ACTIVE,
        "invitedEmail": invited_email,
        "invitedBy": invited_by,
        "joinedAt": now_iso(),
    }
    try:
        dynamo.members().put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(companyId) AND attribute_not_exists(userId)",
        )
    except dynamo.members().meta.client.exceptions.ConditionalCheckFailedException:
        item = dynamo.members().get_item(
            Key={"companyId": company_id, "userId": user_id}
        ).get("Item", {})
    return item


def get_membership(company_id: str, user_id: str) -> Optional[Dict]:
    member = dynamo.members().get_item(
        Key={"companyId": company_id, "userId": user_id}
    ).get("Item")
    if not member or member.get("status") != ACTIVE:
        return None
    return member


def lazy_migrate_company(caller: Caller) -> Optional[Dict]:
    """FR-15.7. Add the original login as Owner to a pre-version-2 company."""
    company = dynamo.organisations().get_item(
        Key={"organisationId": caller.user_id}
    ).get("Item")
    if not company:
        return None

    # Only a login that has never held a membership row is migrated. A row
    # that exists, even as REMOVED, is a decision a team Owner made, and the
    # original login must not get its Owner role back by signing in again.
    existing = dynamo.members().get_item(
        Key={"companyId": caller.user_id, "userId": caller.user_id}
    ).get("Item")
    if existing:
        return company if existing.get("status") == ACTIVE else None

    ensure_member(
        caller.user_id,
        caller.user_id,
        role=OWNER,
        invited_email=company.get("contactEmail", caller.email),
        invited_by=caller.user_id,
    )
    return company


def resolve_company_id(caller: Caller) -> Optional[str]:
    if caller.is_admin:
        return None

    memberships = dynamo.query_all(
        dynamo.members(),
        key_condition=Key("userId").eq(caller.user_id),
        index_name="UserMembershipIndex",
        limit=20,
    )
    active = [
        membership
        for membership in memberships
        if membership.get("status") == ACTIVE
    ]
    if active:
        return str(active[0].get("companyId", "")) or None

    company = lazy_migrate_company(caller)
    return company.get("companyId") if company else None


def resolve_company_id_for_user(user_id: str) -> Optional[str]:
    memberships = dynamo.query_all(
        dynamo.members(),
        key_condition=Key("userId").eq(user_id),
        index_name="UserMembershipIndex",
        limit=20,
    )
    active = [
        membership
        for membership in memberships
        if membership.get("status") == ACTIVE
    ]
    if active:
        return str(active[0].get("companyId", "")) or None
    return None


def require_team_read(caller: Caller, company_id: str) -> Dict:
    if caller.is_admin:
        return {"companyId": company_id, "role": "ADMIN", "status": ACTIVE}

    resolved = resolve_company_id_for_user(caller.user_id)
    if resolved and company_id not in (resolved, caller.user_id):
        raise ForbiddenError("You are not a member of this company.")
    if company_id == caller.user_id:
        company_id = resolved or company_id

    membership = get_membership(company_id, caller.user_id)
    if not membership:
        raise ForbiddenError("You are not a member of this company.")
    return membership


def require_team_write(caller: Caller, company_id: str) -> Dict:
    membership = require_team_read(caller, company_id)
    if caller.is_admin:
        return membership
    if membership.get("role") not in WRITE_ROLES:
        raise ForbiddenError("You do not have permission to change company data.")
    return membership
