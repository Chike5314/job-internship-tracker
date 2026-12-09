"""Talent-partner registration and verification review."""
from typing import Any, Dict

from botocore.exceptions import ClientError

from common import config, dynamo, partner_verification as verification, storage
from common.auth import get_caller
from common.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from common.responses import created, ok
from common.router import Router, api_handler, parse_body, path_param, query_params
from common.time_utils import now_iso
from common.validation import (
    Errors,
    PARTNER_TYPES,
    VERIFICATION_STATUSES,
    optional_string,
    require_enum,
    require_string,
    validate_partner_verification_upload_request,
)

router = Router("partner-service")


@router.route("POST", "/partners")
def register_partner(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("TalentPartners")
    body = parse_body(event)
    errors = Errors()
    partner_type = require_enum(errors, body, "partnerType", PARTNER_TYPES)
    display_name = require_string(errors, body, "displayName", max_length=200)
    rccm_number = optional_string(body, "rccmNumber", max_length=100) or ""
    niu = optional_string(body, "niu", max_length=100) or ""
    errors.raise_if_any()

    partner = verification.register(
        caller.user_id,
        str(partner_type),
        str(display_name),
        caller.email,
        rccm_number=rccm_number,
        niu=niu,
    )
    return created({"partner": verification.public_partner(partner)})


@router.route("GET", "/partners/mine")
def get_my_partner(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("TalentPartners")
    try:
        partner = verification.get_partner(caller.user_id)
    except NotFoundError:
        return ok({"partner": None})
    return ok({"partner": verification.public_partner(partner)})


@router.route("POST", "/partners/{id}/verification-items")
def create_verification_item_upload(
    event: Dict[str, Any], _context: Any
) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("TalentPartners")
    partner_id = path_param(event, "id")
    _require_partner_owner(caller, partner_id)

    body = parse_body(event)
    errors = Errors()
    file_info = validate_partner_verification_upload_request(
        errors, body, max_bytes=config.MAX_UPLOAD_BYTES
    )
    errors.raise_if_any()
    upload = verification.create_upload(
        partner_id,
        str(file_info["documentType"]),
        str(file_info["fileName"]),
        str(file_info["contentType"]),
        int(file_info["fileSize"]),
        caller.user_id,
    )
    return created(upload)


@router.route("POST", "/partners/{id}/verification-items/{itemId}/complete")
def complete_verification_item_upload(
    event: Dict[str, Any], _context: Any
) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("TalentPartners")
    partner_id = path_param(event, "id")
    _require_partner_owner(caller, partner_id)
    item_id = path_param(event, "itemId")
    item = verification.get_item(partner_id, item_id)
    key = str(item.get("s3Key", ""))
    verification.assert_partner_key(partner_id, key)
    try:
        head = storage.head_object(key)
    except ClientError as error:
        code = str(error.response.get("Error", {}).get("Code", ""))
        if code in {"404", "NoSuchKey", "NotFound"}:
            raise ConflictError("The verification file has not reached storage yet.")
        raise
    updated = verification.mark_uploaded(partner_id, item_id, head)
    return ok({"item": verification.public_item(updated)})


@router.route("GET", "/partners/{id}/verification-items")
def list_verification_items(
    event: Dict[str, Any], _context: Any
) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("TalentPartners", "Admins")
    partner_id = path_param(event, "id")
    if not caller.is_admin:
        _require_partner_owner(caller, partner_id)
    else:
        verification.get_partner(partner_id)
    items = verification.list_items(partner_id, include_pending=not caller.is_admin)
    return ok(
        {
            "partnerId": partner_id,
            "items": [verification.public_item(item) for item in items],
        }
    )


@router.route("GET", "/partners/{id}/verification-items/{itemId}/download-url")
def verification_item_download_url(
    event: Dict[str, Any], _context: Any
) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("TalentPartners", "Admins")
    partner_id = path_param(event, "id")
    if not caller.is_admin:
        _require_partner_owner(caller, partner_id)
    item = verification.get_item(partner_id, path_param(event, "itemId"))
    if item.get("itemStatus") != verification.SUBMITTED or not item.get("s3Key"):
        raise ConflictError("That verification file is not available.")
    key = str(item["s3Key"])
    verification.assert_partner_key(partner_id, key)
    return ok(
        {
            "downloadUrl": storage.presigned_download(
                key, str(item.get("fileName", "")), inline=True
            ),
            "expiresInSeconds": config.PRESIGNED_DOWNLOAD_TTL_SECONDS,
        }
    )


@router.route("GET", "/admin/partners")
def list_partners(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Admins")
    status = query_params(event).get("status", verification.PENDING)
    if status not in VERIFICATION_STATUSES:
        raise ValidationError(
            "Filter by one of: " + ", ".join(sorted(VERIFICATION_STATUSES)) + "."
        )
    partners = verification.list_partners(status)
    return ok(
        {
            "status": status,
            "count": len(partners),
            "partners": [verification.public_partner(partner) for partner in partners],
        }
    )


@router.route("PATCH", "/admin/partners/{id}/status")
def review_partner(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Admins")
    partner_id = path_param(event, "id")
    partner = verification.get_partner(partner_id)
    body = parse_body(event)
    errors = Errors()
    target = require_enum(errors, body, "verificationStatus", VERIFICATION_STATUSES)
    errors.raise_if_any()

    current = str(partner.get("verificationStatus", verification.PENDING))
    transitions = {
        verification.PENDING: {verification.VERIFIED, verification.REJECTED},
        verification.REJECTED: {verification.VERIFIED},
        verification.VERIFIED: {verification.SUSPENDED},
        verification.SUSPENDED: {verification.VERIFIED},
    }
    if target not in transitions.get(current, set()):
        raise ConflictError(
            f"An account that is {current.lower().replace('_', ' ')} cannot be "
            f"set to {str(target).lower().replace('_', ' ')}.",
            {"currentStatus": current, "allowedNext": sorted(transitions.get(current, set()))},
        )

    if target in (verification.REJECTED, verification.SUSPENDED):
        note = require_string(errors, body, "note", max_length=500) or ""
    else:
        note = optional_string(body, "note", max_length=500) or ""
    errors.raise_if_any()

    needs_item_review = target in (verification.VERIFIED, verification.REJECTED) and current in (
        verification.PENDING,
        verification.REJECTED,
    )
    items = verification.list_items(partner_id)
    decisions = None
    if needs_item_review:
        decisions = verification.prepare_admin_review(body.get("itemDecisions"), items)
        if target == verification.VERIFIED:
            verification.validate_approval(partner, items, decisions)
    elif "itemDecisions" in body:
        raise ValidationError("Item decisions are only accepted during verification review.")

    reviewed_at = now_iso()
    history_entry: Dict[str, Any] = {
        "from": current,
        "to": target,
        "by": caller.user_id,
        "note": note,
        "timestamp": reviewed_at,
    }
    if decisions is not None:
        history_entry["itemDecisions"] = [
            {
                **item,
                "reviewedBy": caller.user_id,
                "reviewedAt": reviewed_at,
            }
            for item in decisions
        ]
    changes: Dict[str, Any] = {
        "verificationStatus": target,
        "moderationNote": note,
        "reviewedBy": caller.user_id,
        "reviewedAt": reviewed_at,
        "moderationHistory": list(partner.get("moderationHistory") or []) + [history_entry],
    }
    if target == verification.VERIFIED:
        changes["verifiedBy"] = caller.user_id
        changes["verifiedAt"] = reviewed_at
    if decisions is not None:
        updated = verification.record_admin_decision(
            partner_id,
            decisions,
            caller.user_id,
            expected_status=current,
            partner_changes=changes,
            reviewed_at=reviewed_at,
        )
    else:
        updated = _update_partner(partner_id, current, changes)
    return ok({"partner": verification.public_partner(updated)})


def _update_partner(
    partner_id: str, expected_status: str, changes: Dict[str, Any]
) -> Dict[str, Any]:
    from common import dynamo

    expression, names, values = dynamo.build_update(changes)
    names["#status"] = "verificationStatus"
    values[":expectedStatus"] = expected_status
    try:
        updated = dynamo.partners().update_item(
            Key={"partnerId": partner_id},
            UpdateExpression=expression,
            ConditionExpression="#status = :expectedStatus",
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
            ReturnValues="ALL_NEW",
        )["Attributes"]
    except dynamo.partners().meta.client.exceptions.ConditionalCheckFailedException:
        raise ConflictError("The partner changed during review. Reload and try again.")
    return updated


def _require_partner_owner(caller, partner_id: str) -> None:
    if caller.user_id != partner_id:
        raise ForbiddenError("You can only manage your own talent-partner profile.")
    verification.get_partner(partner_id)


lambda_handler = api_handler(router)
