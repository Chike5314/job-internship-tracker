"""Company verification document records and their retention lifecycle."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
import uuid

from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from common import dynamo, storage
from common.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from common.time_utils import now_iso
from common.validation import VERIFICATION_DOCUMENT_TYPES

PENDING_UPLOAD = "PENDING_UPLOAD"
UPLOADED = "UPLOADED"
DELETED = "DELETED"
PENDING_DELETION = "PENDING_DELETION"
RETENTION_DAYS = 90
UPLOAD_URL_TTL_SECONDS = 15 * 60
ITEM_DECISIONS = {"APPROVED", "REJECTED"}
# The company decision and every document update share one 100-item transaction.
MAX_ATOMIC_REVIEW_DOCUMENTS = 99

_NIU_TYPES = {"NIU_ATTESTATION", "NIU_TAXPAYER_CARD"}
_ADDRESS_TYPES = {
    "ADDRESS_LOCATION_PLAN",
    "ADDRESS_LEASE",
    "ADDRESS_ENEO_BILL",
    "ADDRESS_CAMWATER_BILL",
}


def create_upload(
    company_id: str,
    document_type: str,
    file_name: str,
    content_type: str,
    file_size: int,
    uploaded_by: str,
) -> Dict[str, Any]:
    document_id = uuid.uuid4().hex
    key = storage.build_verification_key(company_id, document_type, file_name)
    assert_company_key(company_id, key)
    expires_at = int(datetime.now(timezone.utc).timestamp()) + UPLOAD_URL_TTL_SECONDS
    item = {
        "companyId": company_id,
        "documentId": document_id,
        "documentType": document_type,
        "fileName": file_name,
        "contentType": content_type,
        "fileSize": file_size,
        "s3Key": key,
        "documentStatus": PENDING_UPLOAD,
        "uploadedBy": uploaded_by,
        "createdAt": now_iso(),
        "uploadExpiresAt": expires_at,
        "preScreenStatus": "NOT_RUN",
        "preScreenFindings": [],
    }
    existing_count = len(list_documents(company_id))
    if existing_count >= MAX_ATOMIC_REVIEW_DOCUMENTS:
        raise ConflictError(
            "This company has reached the maximum number of verification documents."
        )

    serializer = TypeSerializer()
    company_table = dynamo.organisations()
    document_table = dynamo.verification_documents()
    actions = [
        {
            "Put": {
                "TableName": document_table.name,
                "Item": {key: serializer.serialize(value) for key, value in item.items()},
                "ConditionExpression": (
                    "attribute_not_exists(companyId) "
                    "AND attribute_not_exists(documentId)"
                ),
            }
        },
        {
            "Update": {
                "TableName": company_table.name,
                "Key": {"organisationId": serializer.serialize(company_id)},
                "UpdateExpression": (
                    "SET #documentCount = if_not_exists(#documentCount, :initialCount) "
                    "+ :one"
                ),
                "ConditionExpression": (
                    "attribute_not_exists(#documentCount) "
                    "OR #documentCount < :maximum"
                ),
                "ExpressionAttributeNames": {
                    "#documentCount": "verificationDocumentCount"
                },
                "ExpressionAttributeValues": {
                    ":initialCount": serializer.serialize(existing_count),
                    ":one": serializer.serialize(1),
                    ":maximum": serializer.serialize(MAX_ATOMIC_REVIEW_DOCUMENTS),
                },
            }
        },
    ]
    try:
        dynamo.transact_client().transact_write_items(TransactItems=actions)
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") == "TransactionCanceledException":
            raise ConflictError(
                "The company reached its verification document limit. Reload and try again."
            ) from error
        raise

    presigned = storage.presigned_upload(
        key,
        content_type,
        content_length=file_size,
    )
    return {
        "documentId": document_id,
        "uploadUrl": presigned["uploadUrl"],
        "expiresInSeconds": presigned["expiresInSeconds"],
    }


def get_document(company_id: str, document_id: str) -> Dict[str, Any]:
    item = dynamo.verification_documents().get_item(
        Key={"companyId": company_id, "documentId": document_id}
    ).get("Item")
    if not item:
        raise NotFoundError("We could not find that verification document.")
    return item


def list_documents(company_id: str) -> List[Dict[str, Any]]:
    items = dynamo.query_all(
        dynamo.verification_documents(),
        key_condition=Key("companyId").eq(company_id),
        limit=200,
        consistent_read=True,
    )
    return sorted(items, key=lambda item: item.get("createdAt", ""), reverse=True)


def assert_company_key(company_id: str, key: str) -> None:
    if (
        not isinstance(company_id, str)
        or not company_id
        or not company_id.strip()
        or company_id.strip() != company_id
        or company_id in {".", ".."}
        or "/" in company_id
        or "\\" in company_id
    ):
        raise ForbiddenError("That verification document does not belong to this company.")
    prefix = f"company-verification/{company_id}/"
    relative = key[len(prefix):] if key.startswith(prefix) else ""
    parts = relative.split("/")
    if (
        not relative
        or len(parts) != 2
        or parts[0] not in VERIFICATION_DOCUMENT_TYPES
        or not parts[1]
        or "\\" in parts[1]
        or ".." in parts[1]
    ):
        raise ForbiddenError("That verification document does not belong to this company.")


def mark_uploaded(company_id: str, document_id: str, head: Dict[str, Any]) -> Dict[str, Any]:
    item = get_document(company_id, document_id)
    if item.get("documentStatus") != PENDING_UPLOAD:
        raise ConflictError("This verification upload has already been completed.")
    if int(item.get("uploadExpiresAt", 0)) <= int(datetime.now(timezone.utc).timestamp()):
        raise ConflictError("This verification upload has expired. Request a new upload URL.")
    assert_company_key(company_id, str(item.get("s3Key", "")))
    if (
        int(head.get("ContentLength", 0)) != int(item.get("fileSize", 0))
        or head.get("ContentType") != item.get("contentType")
    ):
        raise ValidationError("The uploaded file does not match its signed type and size.")

    table = dynamo.verification_documents()
    try:
        updated = table.update_item(
            Key={"companyId": company_id, "documentId": document_id},
            UpdateExpression="SET #status = :uploaded, uploadedAt = :now",
            ConditionExpression="#status = :pending",
            ExpressionAttributeNames={"#status": "documentStatus"},
            ExpressionAttributeValues={
                ":uploaded": UPLOADED,
                ":pending": PENDING_UPLOAD,
                ":now": now_iso(),
            },
            ReturnValues="ALL_NEW",
        )["Attributes"]
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        raise ConflictError("This verification upload has already been completed.")
    return updated


def prepare_admin_review(
    company_id: str,
    raw_decisions: Any,
) -> List[Dict[str, str]]:
    documents = [
        item
        for item in list_documents(company_id)
        if item.get("documentStatus") == UPLOADED
    ]
    available = {str(item["documentId"]) for item in documents}
    if len(documents) > MAX_ATOMIC_REVIEW_DOCUMENTS:
        raise ConflictError(
            "This company has too many uploaded documents to review in one decision."
        )
    if not isinstance(raw_decisions, list):
        raise ValidationError("Document decisions must be a list.")

    decisions: Dict[str, Dict[str, str]] = {}
    for raw in raw_decisions:
        if not isinstance(raw, dict):
            raise ValidationError("Each document decision must be an object.")
        document_id = raw.get("documentId")
        decision = raw.get("decision")
        note = raw.get("note")
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValidationError("Each document decision needs a document identifier.")
        if document_id in decisions:
            raise ValidationError("A document can have only one decision per review.")
        if not isinstance(decision, str) or decision not in ITEM_DECISIONS:
            raise ValidationError("Each document decision must be APPROVED or REJECTED.")
        if note is not None and not isinstance(note, str):
            raise ValidationError("A document review note must be text.")
        clean_note = note.strip() if isinstance(note, str) else ""
        if len(clean_note) > 500:
            raise ValidationError("A document review note must be 500 characters or fewer.")
        decisions[document_id] = {
            "documentId": document_id,
            "decision": decision,
            **({"note": clean_note} if clean_note else {}),
        }

    if set(decisions) != available:
        raise ConflictError(
            "Record a decision for every uploaded verification document before submitting."
        )

    normalized = [decisions[str(item["documentId"])] for item in documents]
    return normalized


def validate_company_approval(
    company_id: str, decisions: List[Dict[str, str]]
) -> None:
    documents = [
        item
        for item in list_documents(company_id)
        if item.get("documentStatus") == UPLOADED
    ]
    if len(documents) > MAX_ATOMIC_REVIEW_DOCUMENTS:
        raise ConflictError(
            "This company has too many uploaded documents to review in one decision."
        )
    if any(item["decision"] != "APPROVED" for item in decisions):
        raise ConflictError("Approve every verification document before approving the company.")
    types = {str(item.get("documentType")) for item in documents}
    has_rccm = "RCCM_CERTIFICATE" in types
    has_niu = bool(types & _NIU_TYPES)
    has_address = bool(types & _ADDRESS_TYPES)
    if not (has_rccm and has_niu and has_address):
        raise ConflictError(
            "Upload the RCCM certificate, NIU evidence, and address evidence before approval."
        )


def record_admin_decision(
    company_id: str,
    decisions: List[Dict[str, str]],
    admin_id: str,
    *,
    expected_status: str,
    company_changes: Dict[str, Any],
    remove_fields: List[str],
    reviewed_at: str,
) -> Dict[str, Any]:
    documents = [
        item
        for item in list_documents(company_id)
        if item.get("documentStatus") == UPLOADED
    ]
    if len(documents) > MAX_ATOMIC_REVIEW_DOCUMENTS:
        raise ConflictError(
            "This company has too many uploaded documents to review in one decision."
        )
    decision_by_id = {item["documentId"]: item for item in decisions}
    if set(decision_by_id) != {str(item["documentId"]) for item in documents}:
        raise ConflictError(
            "The verification documents changed during review. Reload and try again."
        )

    delete_after = int(
        (datetime.now(timezone.utc) + timedelta(days=RETENTION_DAYS)).timestamp()
    )
    serializer = TypeSerializer()
    company_table = dynamo.organisations()
    current_company = company_table.get_item(
        Key={"organisationId": company_id}, ConsistentRead=True
    )["Item"]
    update_expression, names, values = dynamo.build_update(company_changes)
    if remove_fields:
        removals = []
        for index, field in enumerate(remove_fields):
            alias = f"#remove{index}"
            names[alias] = field
            removals.append(alias)
        update_expression += " REMOVE " + ", ".join(removals)
    names["#verificationStatus"] = "verificationStatus"
    values[":expectedStatus"] = expected_status
    names["#documentCount"] = "verificationDocumentCount"
    expected_document_count = current_company.get("verificationDocumentCount")
    if expected_document_count is None:
        document_count_condition = "attribute_not_exists(#documentCount)"
    else:
        values[":expectedDocumentCount"] = expected_document_count
        document_count_condition = "#documentCount = :expectedDocumentCount"
    company_action = {
        "Update": {
            "TableName": company_table.name,
            "Key": {"organisationId": serializer.serialize(company_id)},
            "UpdateExpression": update_expression,
            "ConditionExpression": (
                "(attribute_not_exists(#verificationStatus) "
                "OR #verificationStatus = :expectedStatus) "
                f"AND {document_count_condition}"
            ),
            "ExpressionAttributeNames": names,
            "ExpressionAttributeValues": {
                key: serializer.serialize(value) for key, value in values.items()
            },
        }
    }

    document_table = dynamo.verification_documents()
    actions = [company_action]
    for item in documents:
        decision = decision_by_id[str(item["documentId"])]
        document_names = {
            "#status": "documentStatus",
            "#decision": "reviewDecision",
            "#reviewNote": "reviewNote",
            "#reviewedBy": "reviewedBy",
            "#reviewedAt": "reviewedAt",
            "#retentionStatus": "retentionStatus",
            "#decisionAt": "decisionAt",
            "#deleteAfter": "deleteAfter",
        }
        document_values = {
            ":uploaded": serializer.serialize(UPLOADED),
            ":decision": serializer.serialize(decision["decision"]),
            ":reviewedBy": serializer.serialize(admin_id),
            ":reviewedAt": serializer.serialize(reviewed_at),
            ":pendingDeletion": serializer.serialize(PENDING_DELETION),
            ":decisionAt": serializer.serialize(reviewed_at),
            ":deleteAfter": serializer.serialize(delete_after),
        }
        update = (
            "SET #decision = :decision, #reviewedBy = :reviewedBy, "
            "#reviewedAt = :reviewedAt, #retentionStatus = :pendingDeletion, "
            "#decisionAt = :decisionAt, #deleteAfter = :deleteAfter"
        )
        if decision.get("note"):
            document_values[":reviewNote"] = serializer.serialize(decision["note"])
            update += ", #reviewNote = :reviewNote"
        else:
            update += " REMOVE #reviewNote"
        actions.append(
            {
                "Update": {
                    "TableName": document_table.name,
                    "Key": {
                        "companyId": serializer.serialize(company_id),
                        "documentId": serializer.serialize(str(item["documentId"])),
                    },
                    "UpdateExpression": update,
                    "ConditionExpression": "#status = :uploaded",
                    "ExpressionAttributeNames": document_names,
                    "ExpressionAttributeValues": document_values,
                }
            }
        )

    try:
        dynamo.transact_client().transact_write_items(TransactItems=actions)
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") == "TransactionCanceledException":
            raise ConflictError(
                "The company or its verification documents changed during review. "
                "Reload and try again."
            ) from error
        raise
    return dynamo.organisations().get_item(
        Key={"organisationId": company_id}, ConsistentRead=True
    )["Item"]


def due_for_deletion(now_epoch: int) -> List[Dict[str, Any]]:
    return dynamo.query_all(
        dynamo.verification_documents(),
        key_condition=(
            Key("retentionStatus").eq(PENDING_DELETION)
            & Key("deleteAfter").lte(now_epoch)
        ),
        index_name="RetentionIndex",
        limit=1000,
    )


def mark_deleted(item: Dict[str, Any]) -> None:
    table = dynamo.verification_documents()
    table.update_item(
        Key={"companyId": item["companyId"], "documentId": item["documentId"]},
        UpdateExpression="SET retentionStatus = :deleted, deletedAt = :now",
        ConditionExpression="retentionStatus = :pending",
        ExpressionAttributeValues={
            ":deleted": DELETED,
            ":pending": PENDING_DELETION,
            ":now": now_iso(),
        },
    )


def public_view(item: Dict[str, Any]) -> Dict[str, Any]:
    return {
        field: item[field]
        for field in (
            "documentId",
            "documentType",
            "fileName",
            "contentType",
            "fileSize",
            "documentStatus",
            "reviewDecision",
            "reviewNote",
            "uploadedAt",
            "reviewedBy",
            "reviewedAt",
            "preScreenStatus",
            "preScreenFindings",
            "deleteAfter",
            "deletedAt",
        )
        if field in item
    }
