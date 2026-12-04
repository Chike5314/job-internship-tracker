"""Talent-partner registration evidence and Admin review."""

from typing import Any, Dict, List
import uuid

from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from common import dynamo, storage
from common.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from common.time_utils import now_iso
from common.validation import (
    PARTNER_TYPES,
    PARTNER_VERIFICATION_DOCUMENT_TYPES,
    VERIFICATION_DOCUMENT_TYPES,
)

PENDING_UPLOAD = "PENDING_UPLOAD"
SUBMITTED = "SUBMITTED"
ITEM_DECISIONS = {"APPROVED", "REJECTED"}
MAX_REVIEW_ITEMS = 99
PENDING = "PENDING_VERIFICATION"
VERIFIED = "VERIFIED"
REJECTED = "REJECTED"
SUSPENDED = "SUSPENDED"

_COMPANY_EVIDENCE = VERIFICATION_DOCUMENT_TYPES
_NIU_TYPES = {"NIU_ATTESTATION", "NIU_TAXPAYER_CARD"}
_ADDRESS_TYPES = {
    "ADDRESS_LOCATION_PLAN",
    "ADDRESS_LEASE",
    "ADDRESS_ENEO_BILL",
    "ADDRESS_CAMWATER_BILL",
}


def register(
    partner_id: str,
    partner_type: str,
    display_name: str,
    email: str,
    *,
    rccm_number: str = "",
    niu: str = "",
) -> Dict[str, Any]:
    if partner_type not in PARTNER_TYPES:
        raise ValidationError("Choose an independent recruiter, agency, or placement office.")
    if partner_type == "AGENCY" and (not rccm_number.strip() or not niu.strip()):
        raise ValidationError("Agency registration needs its RCCM number and NIU.")

    now = now_iso()
    partner = {
        "partnerId": partner_id,
        "partnerType": partner_type,
        "displayName": display_name,
        "contactEmail": email,
        "verificationStatus": PENDING,
        "verificationItemCount": 1 if partner_type == "INDEPENDENT_RECRUITER" else 0,
        "preScreenStatus": "NOT_RUN",
        "preScreenFindings": [],
        "createdAt": now,
        "moderationHistory": [],
    }
    if rccm_number:
        partner["rccmNumber"] = rccm_number
    if niu:
        partner["niu"] = niu

    serializer = TypeSerializer()
    table = dynamo.partners()
    actions = [
        {
            "Put": {
                "TableName": table.name,
                "Item": {
                    key: serializer.serialize(value) for key, value in partner.items()
                },
                "ConditionExpression": "attribute_not_exists(partnerId)",
            }
        }
    ]
    if partner_type == "INDEPENDENT_RECRUITER":
        identity_item = {
            "partnerId": partner_id,
            "itemId": "identity-check",
            "itemType": "IDENTITY_CHECK",
            "itemStatus": SUBMITTED,
            "preScreenStatus": "NOT_RUN",
            "preScreenFindings": [],
            "createdAt": now,
        }
        item_table = dynamo.partner_verification_items()
        actions.append(
            {
                "Put": {
                    "TableName": item_table.name,
                    "Item": {
                        key: serializer.serialize(value)
                        for key, value in identity_item.items()
                    },
                    "ConditionExpression": (
                        "attribute_not_exists(partnerId) AND attribute_not_exists(itemId)"
                    ),
                }
            }
        )

    try:
        dynamo.transact_client().transact_write_items(TransactItems=actions)
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") == "TransactionCanceledException":
            raise ConflictError("This account already has a talent-partner profile.") from error
        raise
    return partner


def get_partner(partner_id: str) -> Dict[str, Any]:
    item = dynamo.partners().get_item(
        Key={"partnerId": partner_id}, ConsistentRead=True
    ).get("Item")
    if not item:
        raise NotFoundError("We could not find that talent-partner profile.")
    return item


def list_partners(status: str) -> List[Dict[str, Any]]:
    return dynamo.query_all(
        dynamo.partners(),
        key_condition=Key("verificationStatus").eq(status),
        index_name="PartnerVerificationIndex",
        limit=500,
    )


def list_items(partner_id: str, *, include_pending: bool = False) -> List[Dict[str, Any]]:
    items = dynamo.query_all(
        dynamo.partner_verification_items(),
        key_condition=Key("partnerId").eq(partner_id),
        limit=200,
        consistent_read=True,
    )
    if not include_pending:
        items = [item for item in items if item.get("itemStatus") == SUBMITTED]
    return sorted(items, key=lambda item: item.get("createdAt", ""))


def get_item(partner_id: str, item_id: str) -> Dict[str, Any]:
    item = dynamo.partner_verification_items().get_item(
        Key={"partnerId": partner_id, "itemId": item_id}, ConsistentRead=True
    ).get("Item")
    if not item:
        raise NotFoundError("We could not find that verification item.")
    return item


def _allowed_document_types(partner_type: str) -> set:
    if partner_type == "AGENCY":
        return _COMPANY_EVIDENCE
    if partner_type == "INDEPENDENT_RECRUITER":
        return {"PROFESSIONAL_REFERENCE"}
    if partner_type == "PLACEMENT_OFFICE":
        return {"INSTITUTIONAL_LETTER"}
    return set()


def create_upload(
    partner_id: str,
    document_type: str,
    file_name: str,
    content_type: str,
    file_size: int,
    uploaded_by: str,
) -> Dict[str, Any]:
    partner = get_partner(partner_id)
    if partner.get("verificationStatus") not in (PENDING, REJECTED):
        raise ConflictError("Evidence can be uploaded while the partner is awaiting review.")
    if document_type not in _allowed_document_types(str(partner.get("partnerType", ""))):
        raise ValidationError("That evidence type does not apply to this partner account.")

    items = list_items(partner_id, include_pending=True)
    if len(items) >= MAX_REVIEW_ITEMS:
        raise ConflictError("This account has reached the verification item limit.")

    item_id = uuid.uuid4().hex
    key = storage.build_partner_verification_key(partner_id, document_type, file_name)
    item = {
        "partnerId": partner_id,
        "itemId": item_id,
        "itemType": "DOCUMENT",
        "documentType": document_type,
        "fileName": file_name,
        "contentType": content_type,
        "fileSize": file_size,
        "s3Key": key,
        "itemStatus": PENDING_UPLOAD,
        "preScreenStatus": "NOT_RUN",
        "preScreenFindings": [],
        "uploadedBy": uploaded_by,
        "createdAt": now_iso(),
    }
    serializer = TypeSerializer()
    partner_table = dynamo.partners()
    item_table = dynamo.partner_verification_items()
    actions = [
        {
            "Put": {
                "TableName": item_table.name,
                "Item": {name: serializer.serialize(value) for name, value in item.items()},
                "ConditionExpression": (
                    "attribute_not_exists(partnerId) AND attribute_not_exists(itemId)"
                ),
            }
        },
        {
            "Update": {
                "TableName": partner_table.name,
                "Key": {"partnerId": serializer.serialize(partner_id)},
                "UpdateExpression": (
                    "SET verificationItemCount = "
                    "if_not_exists(verificationItemCount, :zero) + :one"
                ),
                "ConditionExpression": (
                    "(#status = :pending OR #status = :rejected) "
                    "AND (attribute_not_exists(verificationItemCount) "
                    "OR verificationItemCount < :maximum)"
                ),
                "ExpressionAttributeNames": {"#status": "verificationStatus"},
                "ExpressionAttributeValues": {
                    ":zero": serializer.serialize(len(items)),
                    ":one": serializer.serialize(1),
                    ":maximum": serializer.serialize(MAX_REVIEW_ITEMS),
                    ":pending": serializer.serialize(PENDING),
                    ":rejected": serializer.serialize(REJECTED),
                },
            }
        },
    ]
    try:
        dynamo.transact_client().transact_write_items(TransactItems=actions)
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") == "TransactionCanceledException":
            raise ConflictError(
                "The partner profile changed during upload preparation. Reload and try again."
            ) from error
        raise

    upload = storage.presigned_upload(key, content_type, content_length=file_size)
    return {
        "itemId": item_id,
        "uploadUrl": upload["uploadUrl"],
        "expiresInSeconds": upload["expiresInSeconds"],
    }


def mark_uploaded(
    partner_id: str, item_id: str, head: Dict[str, Any]
) -> Dict[str, Any]:
    item = get_item(partner_id, item_id)
    if item.get("itemStatus") != PENDING_UPLOAD:
        raise ConflictError("This verification upload has already been completed.")
    if (
        int(head.get("ContentLength", 0)) != int(item.get("fileSize", 0))
        or head.get("ContentType") != item.get("contentType")
    ):
        raise ValidationError("The uploaded file does not match its signed type and size.")
    storage_key = str(item.get("s3Key", ""))
    assert_partner_key(partner_id, storage_key)
    table = dynamo.partner_verification_items()
    try:
        updated = table.update_item(
            Key={"partnerId": partner_id, "itemId": item_id},
            UpdateExpression="SET #status = :submitted, uploadedAt = :now",
            ConditionExpression="#status = :pending",
            ExpressionAttributeNames={"#status": "itemStatus"},
            ExpressionAttributeValues={
                ":submitted": SUBMITTED,
                ":pending": PENDING_UPLOAD,
                ":now": now_iso(),
            },
            ReturnValues="ALL_NEW",
        )["Attributes"]
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        raise ConflictError("This verification upload has already been completed.")
    return updated


def assert_partner_key(partner_id: str, key: str) -> None:
    prefix = f"talent-partner-verification/{partner_id}/"
    relative = key[len(prefix):] if key.startswith(prefix) else ""
    parts = relative.split("/")
    if (
        not partner_id
        or partner_id.strip() != partner_id
        or "/" in partner_id
        or "\\" in partner_id
        or len(parts) != 2
        or parts[0] not in PARTNER_VERIFICATION_DOCUMENT_TYPES
        or not parts[1]
        or ".." in parts[1]
        or "\\" in parts[1]
    ):
        raise ForbiddenError("That verification document does not belong to this partner.")


def prepare_admin_review(raw_decisions: Any, items: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    if len(items) > MAX_REVIEW_ITEMS:
        raise ConflictError("This partner has too many verification items to review together.")
    if not isinstance(raw_decisions, list):
        raise ValidationError("Item decisions must be a list.")
    available = {str(item["itemId"]) for item in items}
    decisions: Dict[str, Dict[str, str]] = {}
    for raw in raw_decisions:
        if not isinstance(raw, dict):
            raise ValidationError("Each item decision must be an object.")
        item_id = raw.get("itemId")
        decision = raw.get("decision")
        note = raw.get("note")
        if not isinstance(item_id, str) or not item_id.strip():
            raise ValidationError("Each item decision needs an item identifier.")
        if item_id in decisions:
            raise ValidationError("An item can have only one decision per review.")
        if not isinstance(decision, str) or decision not in ITEM_DECISIONS:
            raise ValidationError("Each item decision must be APPROVED or REJECTED.")
        if note is not None and not isinstance(note, str):
            raise ValidationError("An item review note must be text.")
        clean_note = note.strip() if isinstance(note, str) else ""
        if len(clean_note) > 500:
            raise ValidationError("An item review note must be 500 characters or fewer.")
        decisions[item_id] = {
            "itemId": item_id,
            "decision": decision,
            **({"note": clean_note} if clean_note else {}),
        }
    if set(decisions) != available:
        raise ConflictError("Record a decision for every submitted verification item.")
    return [decisions[str(item["itemId"])] for item in items]


def validate_approval(
    partner: Dict[str, Any],
    items: List[Dict[str, Any]],
    decisions: List[Dict[str, str]],
) -> None:
    if any(item["decision"] != "APPROVED" for item in decisions):
        raise ConflictError("Approve every verification item before approving the partner.")
    types = {str(item.get("documentType")) for item in items}
    partner_type = partner.get("partnerType")
    if partner_type == "AGENCY":
        complete = (
            "RCCM_CERTIFICATE" in types
            and bool(types & _NIU_TYPES)
            and bool(types & _ADDRESS_TYPES)
        )
    elif partner_type == "INDEPENDENT_RECRUITER":
        complete = (
            "identity-check" in {str(item["itemId"]) for item in items}
            and "PROFESSIONAL_REFERENCE" in types
        )
    else:
        complete = "INSTITUTIONAL_LETTER" in types
    if not complete:
        raise ConflictError("Submit every required verification item before approval.")


def record_admin_decision(
    partner_id: str,
    decisions: List[Dict[str, str]],
    admin_id: str,
    *,
    expected_status: str,
    partner_changes: Dict[str, Any],
    reviewed_at: str,
) -> Dict[str, Any]:
    current_partner = get_partner(partner_id)
    items = list_items(partner_id)
    decision_by_id = {item["itemId"]: item for item in decisions}
    if set(decision_by_id) != {str(item["itemId"]) for item in items}:
        raise ConflictError("The verification items changed during review. Reload and try again.")

    serializer = TypeSerializer()
    update, names, values = dynamo.build_update(partner_changes)
    names["#status"] = "verificationStatus"
    values[":expectedStatus"] = expected_status
    names["#itemCount"] = "verificationItemCount"
    expected_count = current_partner.get("verificationItemCount", len(items))
    values[":expectedCount"] = expected_count
    partner_action = {
        "Update": {
            "TableName": dynamo.partners().name,
            "Key": {"partnerId": serializer.serialize(partner_id)},
            "UpdateExpression": update,
            "ConditionExpression": (
                "#status = :expectedStatus AND #itemCount = :expectedCount"
            ),
            "ExpressionAttributeNames": names,
            "ExpressionAttributeValues": {
                key: serializer.serialize(value) for key, value in values.items()
            },
        }
    }
    actions = [partner_action]
    for item in items:
        decision = decision_by_id[str(item["itemId"])]
        item_names = {
            "#itemStatus": "itemStatus",
            "#reviewDecision": "reviewDecision",
            "#reviewedBy": "reviewedBy",
            "#reviewedAt": "reviewedAt",
            "#reviewNote": "reviewNote",
        }
        item_values = {
            ":submitted": serializer.serialize(SUBMITTED),
            ":decision": serializer.serialize(decision["decision"]),
            ":reviewedBy": serializer.serialize(admin_id),
            ":reviewedAt": serializer.serialize(reviewed_at),
        }
        expression = (
            "SET #reviewDecision = :decision, #reviewedBy = :reviewedBy, "
            "#reviewedAt = :reviewedAt"
        )
        if decision.get("note"):
            item_values[":reviewNote"] = serializer.serialize(decision["note"])
            expression += ", #reviewNote = :reviewNote"
        else:
            expression += " REMOVE #reviewNote"
        actions.append(
            {
                "Update": {
                    "TableName": dynamo.partner_verification_items().name,
                    "Key": {
                        "partnerId": serializer.serialize(partner_id),
                        "itemId": serializer.serialize(str(item["itemId"])),
                    },
                    "UpdateExpression": expression,
                    "ConditionExpression": "#itemStatus = :submitted",
                    "ExpressionAttributeNames": item_names,
                    "ExpressionAttributeValues": item_values,
                }
            }
        )
    try:
        dynamo.transact_client().transact_write_items(TransactItems=actions)
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") == "TransactionCanceledException":
            raise ConflictError(
                "The partner or its verification items changed during review. Reload and try again."
            ) from error
        raise
    return get_partner(partner_id)


def public_item(item: Dict[str, Any]) -> Dict[str, Any]:
    fields = (
        "itemId",
        "itemType",
        "documentType",
        "fileName",
        "contentType",
        "fileSize",
        "itemStatus",
        "preScreenStatus",
        "preScreenFindings",
        "uploadedAt",
        "reviewDecision",
        "reviewNote",
        "reviewedBy",
        "reviewedAt",
    )
    return {field: item[field] for field in fields if field in item}


def public_partner(partner: Dict[str, Any]) -> Dict[str, Any]:
    return {
        field: partner[field]
        for field in (
            "partnerId",
            "partnerType",
            "displayName",
            "contactEmail",
            "rccmNumber",
            "niu",
            "verificationStatus",
            "preScreenStatus",
            "preScreenFindings",
            "createdAt",
            "verifiedAt",
            "verifiedBy",
            "reviewedBy",
            "reviewedAt",
            "moderationNote",
            "moderationHistory",
        )
        if field in partner
    }
