"""Company verification evidence and its Owner/admin access boundary."""

from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

import pytest
from botocore.exceptions import ClientError

from conftest import add_verification_documents, call
from common import config, dynamo, storage, team, verification
from common.errors import ConflictError, ForbiddenError


RECRUITER = ("Companies",)


def company_handler():
    from handlers.company_service.handler import lambda_handler

    return lambda_handler


@pytest.fixture
def verification_company(aws):
    status, payload = call(
        company_handler(),
        "POST",
        "/companies",
        user="owner_1",
        groups=RECRUITER,
        body={
            "companyName": "Verification Company",
            "contactEmail": "owner_1@example.com",
            "companyWebsiteUrl": "https://verification.example.com",
            "rccmNumber": "RC/DLA/2026/B/1234",
            "niu": "M012345678901A",
        },
    )
    assert status == 201
    company_id = payload["company"]["companyId"]

    for user_id, role in (
        ("recruiter_1", team.RECRUITER),
        ("viewer_1", team.VIEWER),
    ):
        team.ensure_member(
            company_id,
            user_id,
            role=role,
            invited_email=f"{user_id}@example.com",
            invited_by="owner_1",
        )

    return company_id


@pytest.fixture
def foreign_owner(verification_company):
    status, payload = call(
        company_handler(),
        "POST",
        "/companies",
        user="owner_2",
        groups=RECRUITER,
        body={
            "companyName": "Another Company",
            "contactEmail": "owner_2@example.com",
            "companyWebsiteUrl": "https://another.example.com",
            "rccmNumber": "RC/DLA/2026/B/5678",
            "niu": "M098765432101B",
        },
    )
    assert status == 201
    return "owner_2", payload["company"]["companyId"]


def upload_document(company_id):
    status, issued = call(
        company_handler(),
        "POST",
        "/companies/{id}/verification-documents",
        user="owner_1",
        groups=RECRUITER,
        path={"id": company_id},
        body={
            "documentType": "RCCM_CERTIFICATE",
            "fileName": "rccm.pdf",
            "contentType": "application/pdf",
            "fileSize": 3,
        },
    )
    assert status == 201
    assert "company-verification" in issued["uploadUrl"]
    assert company_id in issued["uploadUrl"]
    assert "s3Key" not in issued
    signed_headers = parse_qs(urlparse(issued["uploadUrl"]).query)[
        "X-Amz-SignedHeaders"
    ][0].split(";")
    assert {"content-length", "content-type"}.issubset(signed_headers)

    item = dynamo.verification_documents().get_item(
        Key={"companyId": company_id, "documentId": issued["documentId"]}
    )["Item"]
    assert item["s3Key"].startswith(
        f"company-verification/{company_id}/RCCM_CERTIFICATE/"
    )
    storage.put_object(item["s3Key"], b"pdf", "application/pdf")

    status, completed = call(
        company_handler(),
        "POST",
        "/companies/{id}/verification-documents/{documentId}/complete",
        user="owner_1",
        groups=RECRUITER,
        path={"id": company_id, "documentId": issued["documentId"]},
    )
    assert status == 200
    assert completed["document"]["documentStatus"] == verification.UPLOADED
    return issued["documentId"], item["s3Key"]


@pytest.mark.parametrize(
    ("method", "resource", "operation"),
    [
        ("POST", "/companies/{id}/verification-documents", "create"),
        (
            "POST",
            "/companies/{id}/verification-documents/{documentId}/complete",
            "complete",
        ),
    ],
)
@pytest.mark.parametrize(
    ("user", "groups"),
    [
        ("recruiter_1", RECRUITER),
        ("viewer_1", RECRUITER),
        ("outsider_1", RECRUITER),
    ],
)
def test_only_company_owners_can_upload_or_complete_verification_documents(
    verification_company, method, resource, operation, user, groups
):
    path = {"id": verification_company}
    body = None
    if operation == "create":
        body = {
            "documentType": "RCCM_CERTIFICATE",
            "fileName": "rccm.pdf",
            "contentType": "application/pdf",
            "fileSize": 3,
        }
    else:
        path["documentId"] = "missing"
    status, _ = call(
        company_handler(),
        method,
        resource,
        user=user,
        groups=groups,
        path=path,
        body=body,
    )
    assert status == 403


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("rccmNumber", None),
        ("rccmNumber", "   "),
        ("rccmNumber", 12345),
        ("rccmNumber", "R" * 101),
        ("niu", None),
        ("niu", ""),
        ("niu", 12345),
        ("niu", "N" * 101),
    ],
)
def test_registration_rejects_missing_or_structurally_invalid_rccm_and_niu(
    aws, field, value
):
    body = {
        "companyName": "Unverified Registration",
        "contactEmail": "registrant@example.com",
        "companyWebsiteUrl": "https://registrant.example.com",
        "rccmNumber": "RC/DLA/2026/B/1234",
        "niu": "M012345678901A",
    }
    if value is None:
        body.pop(field)
    else:
        body[field] = value

    status, payload = call(
        company_handler(),
        "POST",
        "/companies",
        user="registrant_1",
        groups=RECRUITER,
        body=body,
    )

    assert status == 400
    fields = {item["field"] for item in payload["error"]["details"]["fields"]}
    assert field in fields
    assert not dynamo.organisations().get_item(
        Key={"organisationId": "registrant_1"}
    ).get("Item")


@pytest.mark.parametrize(
    ("changes", "invalid_field"),
    [
        ({"fileName": "rccm.exe"}, "fileName"),
        ({"contentType": "text/plain"}, "contentType"),
        ({"contentType": "image/jpeg"}, "contentType"),
        ({"fileSize": 0}, "fileSize"),
        ({"fileSize": config.MAX_UPLOAD_BYTES + 1}, "fileSize"),
        ({"fileSize": True}, "fileSize"),
    ],
)
def test_verification_upload_rejects_invalid_file_type_or_size(
    verification_company, changes, invalid_field
):
    body = {
        "documentType": "RCCM_CERTIFICATE",
        "fileName": "rccm.pdf",
        "contentType": "application/pdf",
        "fileSize": 3,
    }
    body.update(changes)

    status, payload = call(
        company_handler(),
        "POST",
        "/companies/{id}/verification-documents",
        user="owner_1",
        groups=RECRUITER,
        path={"id": verification_company},
        body=body,
    )

    assert status == 400
    fields = {item["field"] for item in payload["error"]["details"]["fields"]}
    assert invalid_field in fields
    assert dynamo.verification_documents().scan()["Items"] == []


def test_verification_upload_limit_preserves_atomic_review_capacity(verification_company):
    dynamo.organisations().update_item(
        Key={"organisationId": verification_company},
        UpdateExpression="SET verificationDocumentCount = :maximum",
        ExpressionAttributeValues={
            ":maximum": verification.MAX_ATOMIC_REVIEW_DOCUMENTS
        },
    )

    status, _ = call(
        company_handler(),
        "POST",
        "/companies/{id}/verification-documents",
        user="owner_1",
        groups=RECRUITER,
        path={"id": verification_company},
        body={
            "documentType": "RCCM_CERTIFICATE",
            "fileName": "rccm.pdf",
            "contentType": "application/pdf",
            "fileSize": 3,
        },
    )

    assert status == 409
    assert dynamo.verification_documents().scan()["Items"] == []


@pytest.mark.parametrize(
    ("method", "resource"),
    [
        ("POST", "/companies/{id}/verification-documents"),
        ("POST", "/companies/{id}/verification-documents/{documentId}/complete"),
        ("GET", "/companies/{id}/verification-documents"),
        ("GET", "/companies/{id}/verification-documents/{documentId}/download-url"),
    ],
)
def test_unauthenticated_verification_requests_require_sign_in(
    verification_company, method, resource
):
    status, _ = call(
        company_handler(),
        method,
        resource,
        path={"id": verification_company, "documentId": "missing"},
        body={
            "documentType": "RCCM_CERTIFICATE",
            "fileName": "rccm.pdf",
            "contentType": "application/pdf",
            "fileSize": 3,
        },
    )
    assert status == 401


@pytest.mark.parametrize(
    ("method", "resource"),
    [
        ("GET", "/companies/{id}/verification-documents"),
        ("GET", "/companies/{id}/verification-documents/{documentId}/download-url"),
    ],
)
@pytest.mark.parametrize(
    ("user", "groups"),
    [
        ("recruiter_1", RECRUITER),
        ("viewer_1", RECRUITER),
        ("outsider_1", RECRUITER),
    ],
)
def test_only_company_owners_and_admins_can_read_verification_documents(
    verification_company, method, resource, user, groups
):
    document_id, _ = upload_document(verification_company)
    path = {"id": verification_company}
    if "documentId" in resource:
        path["documentId"] = document_id

    status, _ = call(
        company_handler(),
        method,
        resource,
        user=user,
        groups=groups,
        path=path,
    )
    assert status == 403


@pytest.mark.parametrize(
    ("method", "resource"),
    [
        ("POST", "/companies/{id}/verification-documents"),
        ("POST", "/companies/{id}/verification-documents/{documentId}/complete"),
        ("GET", "/companies/{id}/verification-documents"),
        ("GET", "/companies/{id}/verification-documents/{documentId}/download-url"),
    ],
)
def test_owner_from_another_company_cannot_access_verification_documents(
    verification_company, foreign_owner, method, resource
):
    document_id, _ = upload_document(verification_company)
    foreign_user, _ = foreign_owner
    path = {"id": verification_company, "documentId": document_id}
    body = {
        "documentType": "RCCM_CERTIFICATE",
        "fileName": "rccm.pdf",
        "contentType": "application/pdf",
        "fileSize": 3,
    }

    status, _ = call(
        company_handler(),
        method,
        resource,
        user=foreign_user,
        groups=RECRUITER,
        path=path,
        body=body,
    )
    assert status == 403


@pytest.mark.parametrize(
    "company_id",
    ["", ".", "..", "../different-org", "org/other", "org\\other"],
)
def test_verification_key_builder_rejects_unsafe_organisation_segments(company_id):
    with pytest.raises(ForbiddenError):
        storage.build_verification_key(
            company_id, "RCCM_CERTIFICATE", "rccm.pdf"
        )


@pytest.mark.parametrize("document_type", ["../other", "UNKNOWN_DOCUMENT"])
def test_verification_key_builder_rejects_unsupported_document_types(document_type):
    with pytest.raises(ForbiddenError):
        storage.build_verification_key("company_1", document_type, "document.pdf")


@pytest.mark.parametrize(
    ("user", "groups"),
    [
        ("owner_1", RECRUITER),
        ("admin_1", ("Admins",)),
    ],
)
def test_owner_upload_and_authorized_read_work(verification_company, user, groups):
    document_id, key = upload_document(verification_company)

    status, listed = call(
        company_handler(),
        "GET",
        "/companies/{id}/verification-documents",
        user=user,
        groups=groups,
        path={"id": verification_company},
    )
    assert status == 200
    assert [document["documentId"] for document in listed["documents"]] == [document_id]
    assert "s3Key" not in listed["documents"][0]

    status, download = call(
        company_handler(),
        "GET",
        "/companies/{id}/verification-documents/{documentId}/download-url",
        user=user,
        groups=groups,
        path={"id": verification_company, "documentId": document_id},
    )
    assert status == 200
    assert download["downloadUrl"].startswith("http")
    assert "company-verification" in download["downloadUrl"]
    assert download["expiresInSeconds"] == config.PRESIGNED_DOWNLOAD_TTL_SECONDS
    assert "s3Key" not in download
    assert "X-Amz-Signature" in parse_qs(
        urlparse(download["downloadUrl"]).query
    )
    assert storage._client().get_object(
        Bucket="test-documents", Key=key
    )["Body"].read() == b"pdf"


@pytest.mark.parametrize(
    ("company_decision", "item_decision"),
    [("VERIFIED", "APPROVED"), ("REJECTED", "REJECTED")],
)
def test_admin_records_item_decisions_with_audit_metadata(
    verification_company, company_decision, item_decision
):
    document_ids = add_verification_documents(
        company_handler(), verification_company, "owner_1"
    )
    decisions = [
        {
            "documentId": document_id,
            "decision": item_decision,
            "note": "The evidence was reviewed.",
        }
        for document_id in document_ids
    ]

    status, result = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/status",
        user="admin_1",
        groups=("Admins",),
        path={"id": verification_company},
        body={
            "verificationStatus": company_decision,
            "documentDecisions": decisions,
            "note": "Company decision recorded.",
        },
    )

    assert status == 200
    assert result["company"]["verificationStatus"] == company_decision
    assert len(result["company"]["moderationHistory"][-1]["documentDecisions"]) == 3
    for document_id in document_ids:
        item = verification.get_document(verification_company, document_id)
        assert item["reviewDecision"] == item_decision
        assert item["reviewNote"] == "The evidence was reviewed."
        assert item["reviewedBy"] == "admin_1"
        assert item["reviewedAt"]
        assert item["decisionAt"] == item["reviewedAt"]

    status, listed = call(
        company_handler(),
        "GET",
        "/companies/{id}/verification-documents",
        user="admin_1",
        groups=("Admins",),
        path={"id": verification_company},
    )
    assert status == 200
    assert {item["reviewDecision"] for item in listed["documents"]} == {item_decision}
    assert all(item["reviewedBy"] == "admin_1" for item in listed["documents"])
    assert "s3Key" not in listed["documents"][0]


def test_scheduled_retention_deletes_files_and_keeps_review_records(
    verification_company,
):
    document_ids = add_verification_documents(
        company_handler(), verification_company, "owner_1"
    )
    decisions = [
        {"documentId": document_id, "decision": "APPROVED"}
        for document_id in document_ids
    ]
    status, _ = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/status",
        user="admin_1",
        groups=("Admins",),
        path={"id": verification_company},
        body={"verificationStatus": "VERIFIED", "documentDecisions": decisions},
    )
    assert status == 200

    table = dynamo.verification_documents()
    for document_id in document_ids:
        item = verification.get_document(verification_company, document_id)
        assert item["deleteAfter"] >= int(
            datetime.now(timezone.utc).timestamp()
        ) + 89 * 24 * 60 * 60
        table.update_item(
            Key={"companyId": verification_company, "documentId": document_id},
            UpdateExpression="SET deleteAfter = :due",
            ExpressionAttributeValues={":due": 0},
        )

    from handlers.processor_service.handler import lambda_handler as processor_handler

    result = processor_handler({"task": "EXPIRE_VERIFICATION_DOCUMENTS"}, None)

    assert result == {"checked": 3, "deleted": 3}
    for document_id in document_ids:
        item = verification.get_document(verification_company, document_id)
        assert item["retentionStatus"] == verification.DELETED
        assert item["reviewDecision"] == "APPROVED"
        assert item["reviewedBy"] == "admin_1"
        assert item["reviewedAt"]
        with pytest.raises(ClientError) as error:
            storage._client().get_object(
                Bucket="test-documents", Key=item["s3Key"]
            )
        assert error.value.response["Error"]["Code"] == "NoSuchKey"


@pytest.mark.parametrize(
    ("user", "groups"),
    [
        ("owner_1", RECRUITER),
        ("recruiter_1", RECRUITER),
        ("viewer_1", RECRUITER),
        ("outsider_1", RECRUITER),
        ("applicant_1", ("Applicants",)),
    ],
)
def test_only_platform_admins_can_review_company_verification(
    verification_company, user, groups
):
    status, _ = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/status",
        user=user,
        groups=groups,
        path={"id": verification_company},
        body={"verificationStatus": "REJECTED", "note": "Needs changes."},
    )

    assert status == 403


def test_unauthenticated_user_cannot_review_company_verification(verification_company):
    status, _ = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/status",
        path={"id": verification_company},
        body={"verificationStatus": "REJECTED", "note": "Needs changes."},
    )

    assert status == 401


def test_admin_must_decide_every_uploaded_item(verification_company):
    document_ids = add_verification_documents(
        company_handler(), verification_company, "owner_1"
    )
    status, _ = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/status",
        user="admin_1",
        groups=("Admins",),
        path={"id": verification_company},
        body={
            "verificationStatus": "REJECTED",
            "documentDecisions": [
                {"documentId": document_ids[0], "decision": "REJECTED"}
            ],
            "note": "The evidence needs to be corrected.",
        },
    )

    assert status == 409
    assert dynamo.organisations().get_item(
        Key={"organisationId": verification_company}
    )["Item"]["verificationStatus"] == "PENDING_VERIFICATION"
    assert all(
        "reviewDecision" not in verification.get_document(verification_company, document_id)
        for document_id in document_ids
    )


def test_admin_rejection_requires_a_reason(verification_company):
    status, _ = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/status",
        user="admin_1",
        groups=("Admins",),
        path={"id": verification_company},
        body={"verificationStatus": "REJECTED", "documentDecisions": []},
    )

    assert status == 400


def test_admin_cannot_approve_without_required_evidence(verification_company):
    status, _ = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/status",
        user="admin_1",
        groups=("Admins",),
        path={"id": verification_company},
        body={"verificationStatus": "VERIFIED", "documentDecisions": []},
    )

    assert status == 409
    assert dynamo.organisations().get_item(
        Key={"organisationId": verification_company}
    )["Item"]["verificationStatus"] == "PENDING_VERIFICATION"


def test_review_transaction_rolls_back_document_decisions_if_company_changed(
    verification_company,
):
    document_ids = add_verification_documents(
        company_handler(), verification_company, "owner_1"
    )
    decisions = [
        {"documentId": document_id, "decision": "APPROVED"}
        for document_id in document_ids
    ]
    company = dynamo.organisations().get_item(
        Key={"organisationId": verification_company}
    )["Item"]

    with pytest.raises(ConflictError):
        verification.record_admin_decision(
            verification_company,
            decisions,
            "admin_1",
            expected_status="REJECTED",
            company_changes={
                "verificationStatus": "VERIFIED",
                "moderationHistory": company.get("moderationHistory", [])
                + [{"from": "REJECTED", "to": "VERIFIED", "by": "admin_1"}],
            },
            remove_fields=[],
            reviewed_at="2026-10-10T12:00:00+00:00",
        )

    persisted_company = dynamo.organisations().get_item(
        Key={"organisationId": verification_company}
    )["Item"]
    assert persisted_company["verificationStatus"] == "PENDING_VERIFICATION"
    for document_id in document_ids:
        item = verification.get_document(verification_company, document_id)
        assert "reviewDecision" not in item
        assert "reviewedBy" not in item
