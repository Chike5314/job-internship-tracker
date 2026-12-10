"""Company team membership and FR-15 organisation permissions."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional

from boto3.dynamodb.conditions import Key

from common import dynamo
from common.auth import Caller
from common.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from common.time_utils import now_iso

OWNER = "OWNER"
RECRUITER = "RECRUITER"
VIEWER = "VIEWER"
ACTIVE = "ACTIVE"
REMOVED = "REMOVED"
INVITED = "INVITED"
ACCEPTED = "ACCEPTED"
EXPIRED = "EXPIRED"

ROLES = {OWNER, RECRUITER, VIEWER}
WRITE_ROLES = {OWNER, RECRUITER}
INVITE_TTL_DAYS = 7


def generate_invite_token() -> str:
    return secrets.token_urlsafe(32)


def invite_token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def invite_expiry_epoch() -> int:
    return int((datetime.now(timezone.utc) + timedelta(days=INVITE_TTL_DAYS)).timestamp())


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


def protect_last_owner(
    company_id: str,
    target_user_id: str,
    *,
    target_role: str,
) -> None:
    """FR-15.5. Keep at least one Owner when membership roles change."""
    member = get_membership(company_id, target_user_id)
    if not member:
        raise ConflictError("That person is not an active member of the company.")

    removes_ownership = target_role == REMOVED or target_role not in (OWNER,)
    if not removes_ownership:
        return

    owners = dynamo.query_all(
        dynamo.members(),
        key_condition=Key("companyId").eq(company_id),
        limit=100,
    )
    active_owners = [
        row
        for row in owners
        if row.get("status") == ACTIVE and row.get("role") == OWNER
    ]
    if len(active_owners) == 1 and active_owners[0].get("userId") == target_user_id:
        raise ConflictError("A company must keep at least one Owner.")


def change_member_role(company_id: str, user_id: str, target_role: str) -> Dict:
    """Apply a role change without removing the company's final Owner."""
    if target_role not in ROLES:
        raise ValueError("Unknown company team role.")
    protect_last_owner(company_id, user_id, target_role=target_role)
    dynamo.members().update_item(
        Key={"companyId": company_id, "userId": user_id},
        UpdateExpression="SET #role = :role",
        ConditionExpression="#status = :active",
        ExpressionAttributeNames={"#role": "role", "#status": "status"},
        ExpressionAttributeValues={":role": target_role, ":active": ACTIVE},
        ReturnValues="ALL_NEW",
    )
    return get_membership(company_id, user_id) or {}


def remove_member(company_id: str, user_id: str) -> Dict:
    """FR-15.4 and FR-15.5. End access while keeping the membership readable."""
    protect_last_owner(company_id, user_id, target_role=REMOVED)
    updated = dynamo.members().update_item(
        Key={"companyId": company_id, "userId": user_id},
        UpdateExpression="SET #status = :removed",
        ConditionExpression="#status = :active",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={":removed": REMOVED, ":active": ACTIVE},
        ReturnValues="ALL_NEW",
    )
    return dynamo.from_dynamo(updated["Attributes"])


def create_invitation(
    company_id: str,
    invited_email: str,
    role: str,
    invited_by: str,
) -> Dict:
    if role not in ROLES:
        raise ValueError("Unknown company team role.")

    normalized_email = invited_email.strip().lower()
    raw_token = generate_invite_token()
    invitation = {
        "invitationId": secrets.token_hex(16),
        "companyId": company_id,
        "invitedEmail": normalized_email,
        "role": role,
        "status": INVITED,
        "invitedBy": invited_by,
        "createdAt": now_iso(),
        "expiresAt": invite_expiry_epoch(),
        "tokenHash": invite_token_hash(raw_token),
    }
    dynamo.team_invitations().put_item(Item=invitation)
    return {"invitation": dynamo.from_dynamo(invitation), "rawToken": raw_token}


def find_invitation(raw_token: str) -> Dict:
    if not raw_token:
        raise NotFoundError("That team invitation is not valid.")
    rows = dynamo.query_all(
        dynamo.team_invitations(),
        key_condition=Key("tokenHash").eq(invite_token_hash(raw_token)),
        index_name="TokenHashIndex",
        limit=2,
    )
    if len(rows) != 1:
        raise NotFoundError("That team invitation is not valid.")
    return rows[0]


def accept_invitation(raw_token: str, caller: Caller) -> Dict:
    invitation = find_invitation(raw_token)
    now_epoch = int(datetime.now(timezone.utc).timestamp())

    if invitation.get("status") != INVITED:
        raise ConflictError("This team invitation has already been used.")
    if int(invitation.get("expiresAt", 0)) <= now_epoch:
        raise ConflictError("This team invitation has expired.")
    if caller.email.strip().lower() != str(invitation.get("invitedEmail", "")).strip().lower():
        raise ForbiddenError("This invitation belongs to a different email address.")

    company_id = str(invitation["companyId"])
    member = ensure_member(
        company_id,
        caller.user_id,
        role=str(invitation["role"]),
        invited_email=str(invitation["invitedEmail"]),
        invited_by=str(invitation["invitedBy"]),
    )

    table = dynamo.team_invitations()
    try:
        updated = table.update_item(
            Key={"invitationId": invitation["invitationId"]},
            UpdateExpression="SET #status = :accepted, acceptedAt = :now, acceptedBy = :user",
            ConditionExpression="#status = :invited",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":accepted": ACCEPTED,
                ":invited": INVITED,
                ":now": now_iso(),
                ":user": caller.user_id,
            },
            ReturnValues="ALL_NEW",
        )["Attributes"]
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        raise ConflictError("This team invitation has already been used.")

    return {
        "companyId": company_id,
        "member": member,
        "invitation": dynamo.from_dynamo(updated),
    }
