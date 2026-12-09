"""FR-15.3 and FR-15.4 team invitation integration coverage."""

import pytest

from conftest import REGION, call
from common import dynamo, team
from moto.core import DEFAULT_ACCOUNT_ID
from moto.ses import ses_backends


RECRUITER = ("Companies",)
APPLICANT = ("Applicants",)


def company_handler():
    from handlers.company_service.handler import lambda_handler

    return lambda_handler


@pytest.fixture
def team_world(aws):
    status, registered = call(
        company_handler(),
        "POST",
        "/companies",
        user="owner_1",
        groups=RECRUITER,
        body={
            "companyName": "Invite Company",
            "contactEmail": "owner_1@example.com",
            "companyWebsiteUrl": "https://invite.example.com",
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
    return {"companyId": company_id}


def invite(team_world, *, user="owner_1", groups=RECRUITER, email="invitee@example.com", role="RECRUITER"):
    return call(
        company_handler(),
        "POST",
        "/companies/{id}/members",
        user=user,
        groups=groups,
        email_address=f"{user}@example.com",
        path={"id": team_world["companyId"]},
        body={"email": email, "role": role},
    )


def accept(raw_token, *, user="invitee", email="invitee@example.com", groups=APPLICANT):
    return call(
        company_handler(),
        "POST",
        "/team-invitations/{token}/accept",
        user=user,
        groups=groups,
        email_address=email,
        path={"token": raw_token},
    )


def test_owner_can_invite_and_invitee_accepts(team_world, aws, monkeypatch):
    monkeypatch.setattr(
        "common.cognito.admin_add_company_group",
        lambda *, username: None,
    )
    status, payload = invite(team_world)
    assert status == 201
    assert payload["invitation"]["status"] == "INVITED"
    assert team.get_membership(team_world["companyId"], "invitee") is None

    # The integration fixture uses Moto SES with a verified sender and recipient.
    # Assert the invitation reached SES with the expected recipient and link.
    sent_messages = ses_backends[DEFAULT_ACCOUNT_ID][REGION].sent_messages
    assert len(sent_messages) == 1
    sent_message = sent_messages[0]
    assert sent_message.destinations["ToAddresses"] == ["invitee@example.com"]
    assert sent_message.subject == "You were invited to join Invite Company on Offerline"
    assert "/team-invitations/" in sent_message.body
    assert "/accept" in sent_message.body

    token_hash = None
    rows = dynamo.team_invitations().scan()["Items"]
    assert len(rows) == 1
    token_hash = rows[0]["tokenHash"]
    assert len(token_hash) == 64

    invitation = rows[0]
    raw_token = team.generate_invite_token()
    dynamo.team_invitations().update_item(
        Key={"invitationId": invitation["invitationId"]},
        UpdateExpression="SET tokenHash = :hash",
        ExpressionAttributeValues={
            ":hash": team.invite_token_hash(raw_token),
        },
    )

    status, accepted = accept(raw_token)
    assert status == 200
    assert accepted["member"]["role"] == "RECRUITER"
    assert accepted["member"]["status"] == "ACTIVE"
    assert team.get_membership(team_world["companyId"], "invitee")["status"] == "ACTIVE"


def test_invitation_accept_requires_a_signed_in_user(team_world, aws, monkeypatch):
    monkeypatch.setattr(
        "common.cognito.admin_add_company_group",
        lambda *, username: None,
    )
    _, payload = invite(team_world)
    invitation_id = payload["invitation"]["invitationId"]
    raw_token = team.generate_invite_token()
    dynamo.team_invitations().update_item(
        Key={"invitationId": invitation_id},
        UpdateExpression="SET tokenHash = :hash",
        ExpressionAttributeValues={":hash": team.invite_token_hash(raw_token)},
    )

    status, _ = call(
        company_handler(),
        "POST",
        "/team-invitations/{token}/accept",
        path={"token": raw_token},
    )

    assert status == 401
    assert team.get_membership(team_world["companyId"], "invitee") is None
    assert dynamo.team_invitations().get_item(
        Key={"invitationId": invitation_id}
    )["Item"]["status"] == "INVITED"


def test_accept_only_matches_invited_email(team_world, aws, monkeypatch):
    monkeypatch.setattr(
        "common.cognito.admin_add_company_group",
        lambda *, username: None,
    )
    _, payload = invite(team_world)
    invitation_id = payload["invitation"]["invitationId"]
    invitation = dynamo.team_invitations().get_item(
        Key={"invitationId": invitation_id}
    )["Item"]
    raw_token = team.generate_invite_token()
    dynamo.team_invitations().update_item(
        Key={"invitationId": invitation_id},
        UpdateExpression="SET tokenHash = :hash",
        ExpressionAttributeValues={":hash": team.invite_token_hash(raw_token)},
    )

    status, _ = accept(
        raw_token,
        user="other",
        email="other@example.com",
    )
    assert status == 403


def test_reused_invitation_is_refused(team_world, aws, monkeypatch):
    monkeypatch.setattr(
        "common.cognito.admin_add_company_group",
        lambda *, username: None,
    )
    _, payload = invite(team_world)
    invitation_id = payload["invitation"]["invitationId"]
    raw_token = team.generate_invite_token()
    dynamo.team_invitations().update_item(
        Key={"invitationId": invitation_id},
        UpdateExpression="SET tokenHash = :hash",
        ExpressionAttributeValues={":hash": team.invite_token_hash(raw_token)},
    )
    assert accept(raw_token)[0] == 200
    assert accept(raw_token)[0] == 409


def test_expired_invitation_is_refused(team_world, aws, monkeypatch):
    monkeypatch.setattr(
        "common.cognito.admin_add_company_group",
        lambda *, username: None,
    )
    _, payload = invite(team_world)
    invitation_id = payload["invitation"]["invitationId"]
    raw_token = team.generate_invite_token()
    dynamo.team_invitations().update_item(
        Key={"invitationId": invitation_id},
        UpdateExpression="SET tokenHash = :hash, expiresAt = :expired",
        ExpressionAttributeValues={
            ":hash": team.invite_token_hash(raw_token),
            ":expired": 1,
        },
    )
    status, _ = accept(raw_token)
    assert status == 409


def test_invalid_invitation_token_is_refused(team_world, aws):
    status, _ = accept("not-a-real-token")
    assert status == 404


def test_non_owner_cannot_invite(team_world, aws):
    status, _ = invite(team_world, user="recruiter_1")
    assert status == 403
    status, _ = invite(team_world, user="viewer_1")
    assert status == 403


def test_owner_changes_role_and_removal_revokes_access(team_world, aws):
    status, payload = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/members/{userId}",
        user="owner_1",
        groups=RECRUITER,
        path={
            "id": team_world["companyId"],
            "userId": "recruiter_1",
        },
        body={"role": "VIEWER"},
    )
    assert status == 200
    assert payload["member"]["role"] == "VIEWER"
    assert team.get_membership(team_world["companyId"], "recruiter_1")["role"] == "VIEWER"

    from handlers.jobs_service.handler import lambda_handler as jobs_handler

    status, _ = call(
        jobs_handler,
        "POST",
        "/jobs",
        user="recruiter_1",
        groups=RECRUITER,
        body={
            "title": "Should Be Blocked",
            "description": "A demoted member cannot create postings.",
            "opportunityType": "FULL_TIME_JOB",
            "workModality": "REMOTE",
        },
    )
    assert status == 403

    status, _ = call(
        company_handler(),
        "DELETE",
        "/companies/{id}/members/{userId}",
        user="owner_1",
        groups=RECRUITER,
        path={
            "id": team_world["companyId"],
            "userId": "recruiter_1",
        },
    )
    assert status == 200

    status, _ = call(
        company_handler(),
        "GET",
        "/jobs/mine",
        user="recruiter_1",
        groups=RECRUITER,
    )
    assert status in (403, 404)


def test_non_owner_cannot_change_or_remove(team_world, aws):
    status, _ = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/members/{userId}",
        user="recruiter_1",
        groups=RECRUITER,
        path={
            "id": team_world["companyId"],
            "userId": "viewer_1",
        },
        body={"role": "OWNER"},
    )
    assert status == 403

    status, _ = call(
        company_handler(),
        "DELETE",
        "/companies/{id}/members/{userId}",
        user="viewer_1",
        groups=RECRUITER,
        path={
            "id": team_world["companyId"],
            "userId": "recruiter_1",
        },
    )
    assert status == 403


def test_last_owner_cannot_be_removed_or_demoted(team_world, aws):
    status, _ = call(
        company_handler(),
        "DELETE",
        "/companies/{id}/members/{userId}",
        user="owner_1",
        groups=RECRUITER,
        path={
            "id": team_world["companyId"],
            "userId": "owner_1",
        },
    )
    assert status == 409

    status, _ = call(
        company_handler(),
        "PATCH",
        "/companies/{id}/members/{userId}",
        user="owner_1",
        groups=RECRUITER,
        path={
            "id": team_world["companyId"],
            "userId": "owner_1",
        },
        body={"role": "RECRUITER"},
    )
    assert status == 409
