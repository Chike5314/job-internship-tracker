"""FR-15 company organisation and team role enforcement."""

import pytest

from conftest import call
from common import dynamo, team


RECRUITER_GROUP = ("Companies",)


def company_handler():
    from handlers.company_service.handler import lambda_handler

    return lambda_handler


def jobs_handler():
    from handlers.jobs_service.handler import lambda_handler

    return lambda_handler


def application_handler():
    from handlers.application_service.handler import lambda_handler

    return lambda_handler


@pytest.fixture
def team_world(aws):
    status, registered = call(
        company_handler(),
        "POST",
        "/companies",
        user="owner_1",
        groups=RECRUITER_GROUP,
        body={
            "companyName": "Team Company",
            "contactEmail": "owner_1@example.com",
            "companyWebsiteUrl": "https://team.example.com",
            "rccmNumber": "RC/DLA/2026/B/1234",
            "niu": "M012345678901A",
        },
    )
    assert status == 201
    company_id = registered["company"]["companyId"]

    team.ensure_member(
        company_id,
        "owner_1",
        role=team.OWNER,
        invited_email="owner_1@example.com",
        invited_by="owner_1",
    )
    team.ensure_member(
        company_id,
        "recruiter_1",
        role=team.RECRUITER,
        invited_email="recruiter_1@example.com",
        invited_by="owner_1",
    )
    team.ensure_member(
        company_id,
        "viewer_1",
        role=team.VIEWER,
        invited_email="viewer_1@example.com",
        invited_by="owner_1",
    )

    _, posting = call(
        jobs_handler(),
        "POST",
        "/jobs",
        user="owner_1",
        groups=RECRUITER_GROUP,
        body={
            "title": "Team Engineer",
            "description": "Build company services.",
            "opportunityType": "FULL_TIME_JOB",
            "workModality": "REMOTE",
            "documentRequirements": [
                {"key": "cv", "label": "CV", "kind": "FILE", "required": True}
            ],
        },
    )
    job_id = posting["job"]["jobId"]

    dynamo.applications().put_item(
        Item={
            "applicationId": "app_team",
            "applicantId": "applicant_1",
            "jobId": job_id,
            "applicantJobKey": "applicant_1#" + job_id,
            "companyId": company_id,
            "status": "SUBMITTED",
            "statusHistory": [
                {
                    "status": "SUBMITTED",
                    "changedBy": "applicant_1",
                    "timestamp": "2026-12-01T12:00:00Z",
                    "note": "",
                }
            ],
            "appliedAt": "2026-12-01T12:00:00Z",
            "documents": {},
            "answers": {},
        }
    )

    return {
        "companyId": company_id,
        "jobId": job_id,
        "applicationId": "app_team",
    }


def _user_for_role(role):
    return {
        "Owner": "owner_1",
        "Recruiter": "recruiter_1",
        "Viewer": "viewer_1",
        "NonMember": "outsider_1",
    }[role]


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        ("Owner", True),
        ("Recruiter", True),
        ("Viewer", True),
        ("NonMember", False),
    ],
)
@pytest.mark.parametrize(
    ("method", "resource", "handler_name", "path_kind"),
    [
        ("GET", "/jobs/mine", "jobs", "mine"),
        ("GET", "/jobs/mine/{id}", "jobs", "job"),
        ("GET", "/jobs/{id}/applications", "jobs", "job"),
        ("GET", "/jobs/{id}/analytics", "jobs", "job"),
        ("GET", "/companies/{id}/interviews", "jobs", "company"),
        ("GET", "/companies/{id}/applicants", "jobs", "company"),
        ("GET", "/companies/{id}/analytics", "jobs", "company"),
        ("GET", "/applications/{id}", "application", "application"),
    ],
)
def test_team_read_routes(
    team_world,
    role,
    allowed,
    method,
    resource,
    handler_name,
    path_kind,
):
    handlers = {
        "jobs": jobs_handler(),
        "application": application_handler(),
    }
    path = {}
    if path_kind == "mine":
        pass
    elif path_kind == "job":
        path["id"] = team_world["jobId"]
    elif path_kind == "company":
        path["id"] = team_world["companyId"]
    else:
        path["id"] = team_world["applicationId"]

    status, _ = call(
        handlers[handler_name],
        method,
        resource,
        user=_user_for_role(role),
        groups=RECRUITER_GROUP,
        path=path or None,
    )
    assert (status == 200) is allowed


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        ("Owner", True),
        ("Recruiter", True),
        ("Viewer", False),
        ("NonMember", False),
    ],
)
@pytest.mark.parametrize(
    ("method", "resource", "handler_name", "path_kind", "body"),
    [
        (
            "POST",
            "/jobs",
            "jobs",
            "none",
            {
                "title": "New Role Job",
                "description": "Role matrix coverage.",
                "opportunityType": "FULL_TIME_JOB",
                "workModality": "REMOTE",
            },
        ),
        ("PATCH", "/jobs/{id}", "jobs", "job", {"title": "Updated Team Job"}),
        (
            "PATCH",
            "/jobs/{id}/applications/bulk-status",
            "jobs",
            "job",
            {"applicationIds": ["app_team"], "status": "REJECTED", "note": "Role test"},
        ),
        (
            "PATCH",
            "/companies/{id}",
            "company",
            "company",
            {"officeAddress": "Douala"},
        ),
        (
            "POST",
            "/companies/logo-upload-url",
            "company",
            "none",
            {"fileName": "logo.png", "contentType": "image/png", "fileSize": 100},
        ),
        (
            "POST",
            "/companies/{id}/export",
            "jobs",
            "company",
            {},
        ),
        (
            "PATCH",
            "/applications/{id}/status",
            "application",
            "application",
            {"status": "REJECTED", "note": "Role test"},
        ),
        (
            "POST",
            "/applications/{id}/reinstate",
            "application",
            "application",
            {"note": "Retry"},
        ),
        (
            "POST",
            "/applications/{id}/interview",
            "application",
            "application",
            {
                "scheduledAt": "2027-01-01T10:00:00Z",
                "mode": "ONLINE",
                "durationMinutes": 30,
                "locationOrLink": "https://meet.example.com/team",
            },
        ),
        (
            "PATCH",
            "/applications/{id}/interview",
            "application",
            "application",
            {"action": "CANCEL", "outcomeNote": "Role test"},
        ),
    ],
)
def test_team_write_routes(
    team_world,
    role,
    allowed,
    method,
    resource,
    handler_name,
    path_kind,
    body,
):
    handlers = {
        "jobs": jobs_handler(),
        "company": company_handler(),
        "application": application_handler(),
    }
    path = {}
    if path_kind == "job":
        path["id"] = team_world["jobId"]
    elif path_kind == "company":
        path["id"] = team_world["companyId"]
    elif path_kind == "application":
        path["id"] = team_world["applicationId"]

    if resource == "/applications/{id}/reinstate":
        dynamo.applications().update_item(
            Key={"applicationId": team_world["applicationId"]},
            UpdateExpression="SET #status = :status",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":status": "REJECTED"},
        )
    if resource == "/applications/{id}/interview" and method == "PATCH":
        call(
            application_handler(),
            "POST",
            "/applications/{id}/interview",
            user="owner_1",
            groups=RECRUITER_GROUP,
            path={"id": team_world["applicationId"]},
            body={
                "scheduledAt": "2027-01-01T10:00:00Z",
                "mode": "ONLINE",
                "durationMinutes": 30,
                "locationOrLink": "https://meet.example.com/team",
            },
        )

    status, _ = call(
        handlers[handler_name],
        method,
        resource,
        user=_user_for_role(role),
        groups=RECRUITER_GROUP,
        path=path or None,
        body=body,
    )

    if allowed:
        assert status != 403
    else:
        assert status == 403


def test_lazy_migration_makes_original_login_owner(aws):
    dynamo.organisations().put_item(
        Item={
            "companyId": "legacy_owner",
            "organisationId": "legacy_owner",
            "companyName": "Legacy Company",
            "contactEmail": "legacy_owner@example.com",
            "companyWebsiteUrl": "https://legacy.example.com",
            "verificationStatus": "VERIFIED",
            "createdAt": "2026-12-01T12:00:00Z",
        }
    )
    status, payload = call(
        company_handler(),
        "GET",
        "/companies/mine",
        user="legacy_owner",
        groups=RECRUITER_GROUP,
    )
    assert status == 200
    membership = team.get_membership("legacy_owner", "legacy_owner")
    assert membership["role"] == "OWNER"
    assert payload["company"]["membershipRole"] == "OWNER"


def test_last_owner_cannot_be_removed(team_world):
    with pytest.raises(Exception) as caught:
        team.remove_member(team_world["companyId"], "owner_1")
    assert "at least one Owner" in str(caught.value)


def test_last_owner_cannot_be_demoted(team_world):
    with pytest.raises(Exception) as caught:
        team.change_member_role(team_world["companyId"], "owner_1", team.RECRUITER)
    assert "at least one Owner" in str(caught.value)


def test_one_owner_can_be_removed_when_another_owner_exists(team_world):
    team.ensure_member(
        team_world["companyId"],
        "owner_2",
        role=team.OWNER,
        invited_email="owner_2@example.com",
        invited_by="owner_1",
    )
    removed = team.remove_member(team_world["companyId"], "owner_1")
    assert removed["status"] == "REMOVED"


def test_removed_original_owner_is_not_reinstated_by_lazy_migration(aws):
    from common import dynamo, team
    from common.auth import Caller

    dynamo.organisations().put_item(Item={
        "organisationId": "legacy_owner",
        "companyId": "legacy_owner",
        "companyName": "Legacy Co",
        "verificationStatus": "VERIFIED",
        "createdAt": "2026-01-01T00:00:00Z",
    })
    dynamo.members().put_item(Item={
        "companyId": "legacy_owner",
        "userId": "legacy_owner",
        "role": team.OWNER,
        "status": team.REMOVED,
    })
    caller = Caller(user_id="legacy_owner", email="owner@example.com", name="Owner", groups=["Companies"])

    assert team.resolve_company_id(caller) is None
    row = dynamo.members().get_item(Key={"companyId": "legacy_owner", "userId": "legacy_owner"})["Item"]
    assert row["status"] == team.REMOVED
