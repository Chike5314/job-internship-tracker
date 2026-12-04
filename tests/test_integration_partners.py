"""Partner verification routes, evidence and atomic Admin decisions."""
from urllib.parse import parse_qs, urlparse

import pytest

from common import dynamo, partner_verification, storage
from common.errors import ConflictError
from conftest import call


def partner_handler():
    from handlers.partner_service.handler import lambda_handler

    return lambda_handler


def register_partner(partner_type="AGENCY", partner_id="partner_1"):
    body = {"partnerType": partner_type, "displayName": "Northstar Talent"}
    if partner_type == "AGENCY":
        body.update({"rccmNumber": "RC/2026/123", "niu": "M0123456789"})
    status, payload = call(
        partner_handler(),
        "POST",
        "/partners",
        user=partner_id,
        groups=("TalentPartners",),
        email_address=f"{partner_id}@example.com",
        body=body,
    )
    assert status == 201
    return payload["partner"]


def upload_partner_document(partner_id, document_type):
    status, upload = call(
        partner_handler(),
        "POST",
        "/partners/{id}/verification-items",
        user=partner_id,
        groups=("TalentPartners",),
        path={"id": partner_id},
        body={
            "documentType": document_type,
            "fileName": f"{document_type.lower()}.pdf",
            "contentType": "application/pdf",
            "fileSize": 3,
        },
    )
    assert status == 201
    item = dynamo.partner_verification_items().get_item(
        Key={"partnerId": partner_id, "itemId": upload["itemId"]}
    )["Item"]
    assert item["s3Key"].startswith(
        f"talent-partner-verification/{partner_id}/{document_type}/"
    )
    storage.put_object(item["s3Key"], b"pdf", "application/pdf")
    status, completed = call(
        partner_handler(),
        "POST",
        "/partners/{id}/verification-items/{itemId}/complete",
        user=partner_id,
        groups=("TalentPartners",),
        path={"id": partner_id, "itemId": upload["itemId"]},
    )
    assert status == 200
    return completed["item"]


def agency_evidence(partner_id="partner_1"):
    return [
        upload_partner_document(partner_id, document_type)
        for document_type in (
            "RCCM_CERTIFICATE",
            "NIU_ATTESTATION",
            "ADDRESS_LEASE",
        )
    ]


def decision_for(item, decision="APPROVED"):
    return {
        "itemId": item["itemId"],
        "decision": decision,
        "note": "Checked against the submitted record.",
    }


def review(partner_id, status, decisions, *, note=""):
    return call(
        partner_handler(),
        "PATCH",
        "/admin/partners/{id}/status",
        user="admin_1",
        groups=("Admins",),
        path={"id": partner_id},
        body={
            "verificationStatus": status,
            "note": note,
            "itemDecisions": decisions,
        },
    )


def test_admin_lists_partner_queue_and_reads_each_verification_item(aws):
    partner = register_partner()
    documents = agency_evidence()

    status, queue = call(
        partner_handler(),
        "GET",
        "/admin/partners",
        user="admin_1",
        groups=("Admins",),
        query={"status": "PENDING_VERIFICATION"},
    )
    assert status == 200
    assert [item["partnerId"] for item in queue["partners"]] == [partner["partnerId"]]
    assert queue["partners"][0]["preScreenStatus"] == "NOT_RUN"
    assert queue["partners"][0]["preScreenFindings"] == []

    status, result = call(
        partner_handler(),
        "GET",
        "/partners/{id}/verification-items",
        user="admin_1",
        groups=("Admins",),
        path={"id": partner["partnerId"]},
    )
    assert status == 200
    assert {item["itemId"] for item in result["items"]} == {
        item["itemId"] for item in documents
    }
    assert all("s3Key" not in item for item in result["items"])

    status, link = call(
        partner_handler(),
        "GET",
        "/partners/{id}/verification-items/{itemId}/download-url",
        user="admin_1",
        groups=("Admins",),
        path={"id": partner["partnerId"], "itemId": documents[0]["itemId"]},
    )
    assert status == 200
    assert link["downloadUrl"].startswith("http")
    assert "talent-partner-verification" in link["downloadUrl"]
    assert "X-Amz-Signature" in parse_qs(urlparse(link["downloadUrl"]).query)


@pytest.mark.parametrize(
    ("decision", "target"),
    [("APPROVED", "VERIFIED"), ("REJECTED", "REJECTED")],
)
def test_admin_records_each_partner_decision_atomically_with_overall_outcome(
    aws, decision, target
):
    register_partner()
    documents = agency_evidence()
    status, result = review(
        "partner_1",
        target,
        [decision_for(item, decision) for item in documents],
        note="Review completed.",
    )

    assert status == 200
    assert result["partner"]["verificationStatus"] == target
    assert result["partner"]["reviewedBy"] == "admin_1"
    assert result["partner"]["reviewedAt"]
    assert result["partner"]["moderationHistory"][-1]["by"] == "admin_1"
    for submitted in documents:
        item = partner_verification.get_item("partner_1", submitted["itemId"])
        assert item["reviewDecision"] == decision
        assert item["reviewNote"] == "Checked against the submitted record."
        assert item["reviewedBy"] == "admin_1"
        assert item["reviewedAt"] == result["partner"]["reviewedAt"]


def test_independent_recruiter_review_includes_identity_check(aws):
    register_partner("INDEPENDENT_RECRUITER")
    reference = upload_partner_document("partner_1", "PROFESSIONAL_REFERENCE")
    status, items = call(
        partner_handler(),
        "GET",
        "/partners/{id}/verification-items",
        user="admin_1",
        groups=("Admins",),
        path={"id": "partner_1"},
    )
    assert status == 200
    identity_item = next(item for item in items["items"] if item["itemType"] == "IDENTITY_CHECK")

    status, result = review(
        "partner_1",
        "VERIFIED",
        [decision_for(reference), decision_for(identity_item)],
    )
    assert status == 200
    assert result["partner"]["verificationStatus"] == "VERIFIED"


@pytest.mark.parametrize(
    ("method", "resource", "body"),
    [
        ("GET", "/admin/partners", None),
        (
            "PATCH",
            "/admin/partners/{id}/status",
            {"verificationStatus": "REJECTED", "note": "Needs work.", "itemDecisions": []},
        ),
    ],
)
@pytest.mark.parametrize(
    ("user", "groups"),
    [
        ("owner_1", ("Companies",)),
        ("partner_1", ("TalentPartners",)),
        ("applicant_1", ("Applicants",)),
    ],
)
def test_only_admins_can_access_partner_review_endpoints(
    aws, method, resource, body, user, groups
):
    register_partner()
    status, _ = call(
        partner_handler(),
        method,
        resource,
        user=user,
        groups=groups,
        path={"id": "partner_1"},
        body=body,
    )
    assert status == 403


def test_partner_review_requires_every_item_and_rejection_reason(aws):
    register_partner()
    documents = agency_evidence()

    status, _ = review("partner_1", "REJECTED", [decision_for(documents[0])], note="Needs work.")
    assert status == 409
    assert dynamo.partners().get_item(Key={"partnerId": "partner_1"})["Item"][
        "verificationStatus"
    ] == "PENDING_VERIFICATION"

    status, _ = review("partner_1", "REJECTED", [decision_for(item) for item in documents])
    assert status == 400
    assert all(
        "reviewDecision" not in partner_verification.get_item("partner_1", item["itemId"])
        for item in documents
    )


def test_partner_decision_transaction_rolls_back_when_status_changed(aws):
    register_partner()
    documents = agency_evidence()
    decisions = [decision_for(item) for item in documents]
    with pytest.raises(ConflictError):
        partner_verification.record_admin_decision(
            "partner_1",
            decisions,
            "admin_1",
            expected_status="REJECTED",
            partner_changes={"verificationStatus": "VERIFIED"},
            reviewed_at="2026-12-03T10:00:00+00:00",
        )

    assert dynamo.partners().get_item(Key={"partnerId": "partner_1"})["Item"][
        "verificationStatus"
    ] == "PENDING_VERIFICATION"
    assert all(
        "reviewDecision" not in partner_verification.get_item("partner_1", item["itemId"])
        for item in documents
    )
