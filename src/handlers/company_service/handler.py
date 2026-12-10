"""Company accounts and admin moderation.

Routes
    POST   /companies              register, which is also the verification request
    GET    /companies              admin listing by verification status
    GET    /companies/mine         the account reading itself, from its token
    POST   /companies/logo-upload-url  a presigned PUT for the logo
    GET    /companies/{id}         public details shown beside a posting
    PATCH  /companies/{id}         the account updating its own details
    PATCH  /companies/{id}/status  admin approval, rejection or suspension
    POST   /admin/companies        admin creating a company account directly
    GET    /admin/overview         platform level counts and the queue size

A recruiter account is the company. There is no separate person record behind
it, which is why the partition key here is the Cognito subject identifier.
"""
from typing import Any, Dict, List, Optional

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from common import (
    alerts,
    cognito,
    config,
    dynamo,
    email,
    notifications,
    storage,
    team,
    verification,
)
from common.access import assert_can_read_company, assert_owns_company, get_company
from common.auth import get_caller
from common.errors import ConflictError, ForbiddenError, ValidationError
from common.ids import company_id as new_company_id
from common.responses import created, ok
from common.router import Router, api_handler, parse_body, path_param, query_params
from common.time_utils import now_iso
from common.validation import (
    Errors,
    validate_upload_request,
    VERIFICATION_STATUSES,
    coerce_bool,
    optional_string,
    optional_url,
    require_email,
    require_enum,
    require_https_url,
    require_string,
    validate_verification_upload_request,
)

router = Router("company-service")

PENDING = "PENDING_VERIFICATION"
VERIFIED = "VERIFIED"
REJECTED = "REJECTED"
SUSPENDED = "SUSPENDED"

# What an admin may set, and from where. Approving a suspended account puts it
# straight back to verified rather than through pending again.
ADMIN_TRANSITIONS = {
    PENDING: {VERIFIED, REJECTED},
    VERIFIED: {SUSPENDED},
    REJECTED: {VERIFIED},
    SUSPENDED: {VERIFIED},
}


@router.route("POST", "/companies")
def register_company(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-3.1 and FR-3.3.

    Registration is the verification request. The record lands in
    PENDING_VERIFICATION and nothing it creates can reach applicants until an
    admin approves it.
    """
    caller = get_caller(event)
    if team.resolve_company_id(caller):
        raise ConflictError("This account is already registered as a company.")
    body = parse_body(event)
    errors = Errors()

    company_name = require_string(errors, body, "companyName", max_length=200)
    contact_email = require_email(errors, body, "contactEmail")
    website = require_https_url(errors, body, "companyWebsiteUrl")
    rccm_number = require_string(errors, body, "rccmNumber", max_length=100)
    niu = require_string(errors, body, "niu", max_length=100)
    errors.raise_if_any()

    item = {
        "companyId": caller.user_id,
        "organisationId": caller.user_id,
        "companyName": company_name,
        "contactEmail": contact_email,
        "companyWebsiteUrl": website,
        "rccmNumber": rccm_number,
        "niu": niu,
        "verificationStatus": PENDING,
        "createdAt": now_iso(),
    }
    office_address = optional_string(body, "officeAddress", max_length=500)
    if office_address:
        item["officeAddress"] = office_address
    maps_url = optional_url(body, "googleMapsUrl")
    if maps_url:
        item["googleMapsUrl"] = maps_url

    try:
        dynamo.organisations().put_item(
            Item=item, ConditionExpression="attribute_not_exists(organisationId)"
        )
    except dynamo.organisations().meta.client.exceptions.ConditionalCheckFailedException:
        raise ConflictError("This account is already registered as a company.")

    team.ensure_member(
        item["companyId"],
        caller.user_id,
        role=team.OWNER,
        invited_email=contact_email,
        invited_by=caller.user_id,
    )

    notifications.record(
        caller.user_id,
        notifications.VERIFICATION_RESULT,
        "Your company registration was received and is waiting for review.",
        "/dashboard",
    )
    return created({"company": _public_view(item, full=True)})


@router.route("GET", "/companies/mine")
def get_my_company(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """The account reading itself.

    Its own route rather than a flag on GET /companies/{id}, for the reason
    recorded against GET /jobs/mine: that route is public so that an applicant
    can read a company beside a posting, a public route carries no Cognito
    authorizer, and API Gateway never populates request context claims on a
    route with no authorizer, whatever the client sends in the header. It can
    therefore only ever serve the public view, and the account would never see
    its own contact email or its moderation history. Here the identifier comes
    from the token and nothing is taken from the path at all.
    """
    caller = get_caller(event)
    caller.require("Companies")
    company_id = team.resolve_company_id(caller)
    if not company_id:
        raise ForbiddenError("You are not a member of a company.")
    company = get_company(company_id)
    membership = assert_can_read_company(caller, company_id)
    view = _public_view(company, full=True)
    view["membershipRole"] = membership["role"]
    return ok({"company": view})


@router.route("POST", "/companies/logo-upload-url")
def company_logo_upload_url(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """A presigned PUT for the logo, scoped to a key this account owns.

    Recording the logo on the company is PATCH /companies/{id} with the key,
    made after the upload lands. The transfer goes straight from the browser to
    S3, so issuing the URL is not evidence that anything arrived.
    """
    caller = get_caller(event)
    caller.require("Companies")
    company_id = team.resolve_company_id(caller)
    if not company_id:
        raise ForbiddenError("You are not a member of a company.")
    company = get_company(company_id)
    team.require_team_write(caller, company_id)
    body = parse_body(event)
    errors = Errors()
    file_info = validate_upload_request(
        errors,
        body,
        image_allowed=True,
        image_only=True,
        max_bytes=config.MAX_UPLOAD_BYTES,
    )
    errors.raise_if_any()

    key = storage.build_key(company["companyId"], "logo", file_info["fileName"])
    return created(storage.presigned_upload(key, body.get("contentType")))


@router.route("POST", "/companies/{id}/verification-documents")
def create_verification_document_upload(
    event: Dict[str, Any], _context: Any
) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Companies")
    company_id = path_param(event, "id")
    membership = team.require_team_read(caller, company_id)
    if membership.get("role") != team.OWNER:
        raise ForbiddenError("Only a company Owner can upload verification documents.")

    company = get_company(company_id)
    company_id = str(company["companyId"])
    body = parse_body(event)
    errors = Errors()
    file_info = validate_verification_upload_request(
        errors,
        body,
        max_bytes=config.MAX_UPLOAD_BYTES,
    )
    errors.raise_if_any()
    upload = verification.create_upload(
        company_id,
        str(file_info["documentType"]),
        file_info["fileName"],
        file_info["contentType"],
        int(file_info["fileSize"]),
        caller.user_id,
    )
    return created(upload)


@router.route("POST", "/companies/{id}/verification-documents/{documentId}/complete")
def complete_verification_document_upload(
    event: Dict[str, Any], _context: Any
) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Companies")
    company_id = path_param(event, "id")
    membership = team.require_team_read(caller, company_id)
    if membership.get("role") != team.OWNER:
        raise ForbiddenError("Only a company Owner can complete verification uploads.")

    company_id = str(get_company(company_id)["companyId"])
    document = verification.get_document(
        company_id, path_param(event, "documentId")
    )
    key = str(document.get("s3Key", ""))
    verification.assert_company_key(company_id, key)
    try:
        head = storage.head_object(key)
    except ClientError as error:
        code = str(error.response.get("Error", {}).get("Code", ""))
        if code in {"404", "NoSuchKey", "NotFound"}:
            raise ConflictError("The verification file has not reached storage yet.")
        raise
    updated = verification.mark_uploaded(
        company_id, str(document["documentId"]), head
    )
    return ok({"document": verification.public_view(updated)})


@router.route("GET", "/companies/{id}/verification-documents")
def list_verification_documents(
    event: Dict[str, Any], _context: Any
) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Companies", "Admins")
    company_id = path_param(event, "id")
    _require_verification_read(caller, company_id)
    company_id = str(get_company(company_id)["companyId"])
    documents = [
        verification.public_view(item)
        for item in verification.list_documents(company_id)
        if item.get("documentStatus") != verification.PENDING_UPLOAD
    ]
    return ok({"companyId": company_id, "documents": documents})


@router.route(
    "GET",
    "/companies/{id}/verification-documents/{documentId}/download-url",
)
def verification_document_download_url(
    event: Dict[str, Any], _context: Any
) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Companies", "Admins")
    company_id = path_param(event, "id")
    _require_verification_read(caller, company_id)
    company_id = str(get_company(company_id)["companyId"])
    document = verification.get_document(
        company_id, path_param(event, "documentId")
    )
    if document.get("documentStatus") != verification.UPLOADED:
        raise ConflictError("That verification file is not available.")
    key = str(document.get("s3Key", ""))
    verification.assert_company_key(company_id, key)
    return ok(
        {
            "downloadUrl": storage.presigned_download(
                key, str(document.get("fileName", "")), inline=True
            ),
            "expiresInSeconds": config.PRESIGNED_DOWNLOAD_TTL_SECONDS,
        }
    )


@router.route("GET", "/companies/{id}")
def get_company_details(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-4.3. The website and map link an applicant uses to judge a posting.

    Public route with no authorizer, so the caller is always anonymous and only
    the public view is returned. The account itself reads its full record
    through GET /companies/mine.
    """
    company_id = team.resolve_company_id_for_user(path_param(event, "id"))
    if not company_id:
        company_id = path_param(event, "id")
    company = get_company(company_id)
    return ok({"company": _public_view(company, full=False)})


@router.route("PATCH", "/companies/{id}")
def update_company(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-3.8.

    A change to the name or the website is a change to the two things the admin
    actually checked, so the account returns to pending. Everything else can be
    corrected without losing verified standing.
    """
    caller = get_caller(event)
    caller.require("Companies", "Admins")
    company_id = path_param(event, "id")
    assert_owns_company(caller, company_id)

    company = get_company(company_id)
    company_id = str(company["companyId"])
    body = parse_body(event)
    errors = Errors()
    changes: Dict[str, Any] = {}

    if "companyName" in body:
        changes["companyName"] = require_string(errors, body, "companyName", max_length=200)
    if "companyWebsiteUrl" in body:
        changes["companyWebsiteUrl"] = require_https_url(errors, body, "companyWebsiteUrl")
    if "contactEmail" in body:
        changes["contactEmail"] = require_email(errors, body, "contactEmail")
    if "rccmNumber" in body:
        changes["rccmNumber"] = require_string(
            errors, body, "rccmNumber", max_length=100
        )
    if "niu" in body:
        changes["niu"] = require_string(errors, body, "niu", max_length=100)
    if "officeAddress" in body:
        changes["officeAddress"] = optional_string(body, "officeAddress", max_length=500)
    if "googleMapsUrl" in body:
        changes["googleMapsUrl"] = optional_url(body, "googleMapsUrl")
    errors.raise_if_any()

    if not changes:
        return ok({"company": _public_view(company, full=True)})

    changes = {k: v for k, v in changes.items() if v is not None}

    identity_changed = any(
        field in changes and changes[field] != company.get(field)
        for field in ("companyName", "companyWebsiteUrl", "rccmNumber", "niu")
    )
    was_verified = company.get("verificationStatus") == VERIFIED
    remove_fields = []
    if identity_changed and was_verified:
        changes["verificationStatus"] = PENDING
        # The approval no longer describes what the admin actually checked, so
        # it is cleared rather than left behind as a stale record.
        remove_fields = ["verifiedAt", "verifiedBy"]

    updated = _apply(company_id, changes, remove_fields)

    if identity_changed and was_verified:
        notifications.record(
            company_id,
            notifications.VERIFICATION_RESULT,
            "Your company details changed, so the account is waiting for review again.",
            "/dashboard",
        )
    return ok({"company": _public_view(updated, full=True)})


@router.route("PATCH", "/companies/{id}/status")
def set_verification_status(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-9.1, FR-9.2, FR-9.4, FR-9.10 and FR-16.5.

    Suspension unpublishes the account's active postings immediately, because a
    badge that says suspended while the postings stay visible would not be a
    moderation action at all. Evidence decisions and the company review are
    committed together so the audit cannot show a partial outcome.
    """
    caller = get_caller(event)
    caller.require("Admins")
    company_id = team.resolve_company_id_for_user(path_param(event, "id"))
    if not company_id:
        company_id = path_param(event, "id")
    company = get_company(company_id)
    company_id = str(company["companyId"])

    body = parse_body(event)
    errors = Errors()
    target = require_enum(errors, body, "verificationStatus", VERIFICATION_STATUSES)
    errors.raise_if_any()

    current = company.get("verificationStatus", PENDING)
    if target not in ADMIN_TRANSITIONS.get(current, set()):
        raise ConflictError(
            f"An account that is {current.lower().replace('_', ' ')} cannot be "
            f"set to {target.lower().replace('_', ' ')}.",
            {"currentStatus": current, "allowedNext": sorted(ADMIN_TRANSITIONS.get(current, set()))},
        )

    if target == REJECTED:
        note = require_string(errors, body, "note", max_length=500) or ""
    else:
        note = optional_string(body, "note", max_length=500) or ""
    errors.raise_if_any()

    requires_document_review = target in (VERIFIED, REJECTED) and current in (
        PENDING,
        REJECTED,
    )
    document_decisions = None
    if requires_document_review:
        document_decisions = verification.prepare_admin_review(
            company_id, body.get("documentDecisions")
        )
        if target == VERIFIED:
            verification.validate_company_approval(company_id, document_decisions)
    elif "documentDecisions" in body:
        raise ValidationError("Document decisions are only accepted during company verification review.")

    reviewed_at = now_iso()
    history_entry = {
        "from": current,
        "to": target,
        "by": caller.user_id,
        "note": note,
        "timestamp": reviewed_at,
    }
    if document_decisions is not None:
        history_entry["documentDecisions"] = [
            {
                "documentId": item["documentId"],
                "decision": item["decision"],
                "note": item.get("note", ""),
                "reviewedBy": caller.user_id,
                "reviewedAt": reviewed_at,
            }
            for item in document_decisions
        ]

    changes: Dict[str, Any] = {
        "verificationStatus": target,
        "moderationNote": note,
        # FR-9.4. Appended rather than written over, so a second decision does
        # not erase the reason given for the first one. An account that was
        # suspended and later restored should still show why it was suspended.
        "moderationHistory": list(company.get("moderationHistory") or [])
        + [history_entry],
    }
    remove_fields = []
    if target == VERIFIED:
        changes["verifiedBy"] = caller.user_id
        changes["verifiedAt"] = reviewed_at
    elif target == REJECTED:
        remove_fields = ["verifiedBy", "verifiedAt"]

    # FR-8.2. The alert subscription follows the account's standing, so a
    # suspended account stops receiving application alerts along with everything
    # else it loses.
    if target == VERIFIED and not str(company.get("alertSubscriptionArn", "")).startswith("arn:"):
        subscription = alerts.subscribe_company(company_id, company.get("contactEmail", ""))
        if subscription:
            changes["alertSubscriptionArn"] = subscription
    elif target in (SUSPENDED, REJECTED):
        if alerts.unsubscribe(company.get("alertSubscriptionArn")):
            changes["alertSubscriptionArn"] = ""

    if document_decisions is not None:
        updated = verification.record_admin_decision(
            company_id,
            document_decisions,
            caller.user_id,
            expected_status=current,
            company_changes=changes,
            remove_fields=remove_fields,
            reviewed_at=reviewed_at,
        )
    else:
        updated = _apply(company_id, changes, remove_fields)

    unpublished = 0
    if target in (SUSPENDED, REJECTED):
        unpublished = _unpublish_active_postings(company_id)

    _announce_verification(company, target, note)
    return ok(
        {
            "company": _public_view(updated, full=True),
            "postingsUnpublished": unpublished,
        }
    )


@router.route("POST", "/admin/companies")
def admin_create_company(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """An admin onboarding a company that is not going to register itself.

    A company login is a Cognito account, and companyId is that account's
    subject identifier, so there is no such thing here as a company record
    waiting for somebody to claim it. Creating the company therefore means
    creating the account: Cognito emails the address a temporary password, the
    account is placed in Companies, and the record is written against the new
    subject identifier.

    The account is created already verified by default, because an admin typing
    the details in has done the checking that verification represents. Pass
    verifyNow as false to put it through the normal queue instead.
    """
    caller = get_caller(event)
    caller.require("Admins")
    body = parse_body(event)
    errors = Errors()

    company_name = require_string(errors, body, "companyName", max_length=200)
    contact_email = require_email(errors, body, "contactEmail")
    website = require_https_url(errors, body, "companyWebsiteUrl")
    errors.raise_if_any()

    verify_now = coerce_bool(body.get("verifyNow", True), default=True)

    try:
        created_account = cognito.admin_create_company(
            email=contact_email, company_name=company_name
        )
    except cognito.AccountExistsError:
        raise ConflictError(
            "An account already exists for that email address.",
            {"contactEmail": contact_email},
        )
    except cognito.CognitoUnavailableError:
        raise ConflictError(
            "The account could not be created. Check the address and try again."
        )

    company_id = new_company_id()
    now = now_iso()
    item: Dict[str, Any] = {
        "companyId": company_id,
        "organisationId": company_id,
        "companyName": company_name,
        "contactEmail": contact_email,
        "companyWebsiteUrl": website,
        "verificationStatus": VERIFIED if verify_now else PENDING,
        "createdAt": now,
        "createdByAdmin": caller.user_id,
        "moderationHistory": [
            {
                "from": "NONE",
                "to": VERIFIED if verify_now else PENDING,
                "by": caller.user_id,
                "note": "Account created by an administrator.",
                "timestamp": now,
            }
        ],
    }
    office_address = optional_string(body, "officeAddress", max_length=500)
    if office_address:
        item["officeAddress"] = office_address
    maps_url = optional_url(body, "googleMapsUrl")
    if maps_url:
        item["googleMapsUrl"] = maps_url
    if verify_now:
        item["verifiedBy"] = caller.user_id
        item["verifiedAt"] = now
        subscription = alerts.subscribe_company(company_id, contact_email)
        if subscription:
            item["alertSubscriptionArn"] = subscription

    dynamo.organisations().put_item(Item=item)
    team.ensure_member(
        company_id,
        created_account["userId"],
        role=team.OWNER,
        invited_email=contact_email,
        invited_by=caller.user_id,
    )

    notifications.record(
        company_id,
        notifications.VERIFICATION_RESULT,
        (
            "An administrator created this company account for you. "
            + (
                "It is verified, so you can publish postings."
                if verify_now
                else "It is waiting for review."
            )
        ),
        "/dashboard",
    )
    email.send(
        contact_email,
        f"An account has been created for {company_name}",
        (
            f"An administrator created a recruiter account for {company_name}.\n\n"
            f"Sign in with {contact_email} and the temporary password sent to you "
            f"separately, then set a password of your own.\n\n"
            + ("The account is verified and can publish postings." if verify_now
               else "The account is waiting for verification.")
        ),
    )

    return created(
        {
            "company": _public_view(item, full=True),
            "accountCreated": True,
            "temporaryPasswordSentTo": contact_email,
        }
    )


@router.route("GET", "/admin/overview")
def admin_overview(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-9.5. Platform level counts of users, companies, postings and applications.

    These come from the table metadata DynamoDB already keeps rather than from a
    scan. That figure is refreshed roughly every six hours, so it is described as
    approximate in the response instead of being presented as exact. A count that
    has to be exact would need a counter maintained on write, which is not worth
    adding for a figure nobody acts on.
    """
    caller = get_caller(event)
    caller.require("Admins")

    counts = {
        "users": dynamo.approximate_count(dynamo.users()),
        "companies": dynamo.approximate_count(dynamo.organisations()),
        "postings": dynamo.approximate_count(dynamo.jobs()),
        "applications": dynamo.approximate_count(dynamo.applications()),
    }

    # The verification queue is the number an admin actually acts on, so it is
    # counted exactly off the index rather than read from table metadata.
    pending = dynamo.query_all(
        dynamo.organisations(),
        key_condition=Key("verificationStatus").eq(PENDING),
        index_name="VerificationStatusIndex",
        limit=500,
    )

    return ok(
        {
            "approximateCounts": counts,
            "countsAreApproximate": True,
            "awaitingVerification": len(pending),
        }
    )


@router.route("GET", "/companies")
def list_companies(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-9.3. Served by VerificationStatusIndex rather than by a table scan."""
    caller = get_caller(event)
    caller.require("Admins")

    params = query_params(event)
    status = params.get("status", PENDING)
    if status not in VERIFICATION_STATUSES:
        raise ValidationError(
            "Filter by one of: " + ", ".join(sorted(VERIFICATION_STATUSES)) + "."
        )

    items = dynamo.query_all(
        dynamo.organisations(),
        key_condition=Key("verificationStatus").eq(status),
        index_name="VerificationStatusIndex",
        limit=200,
    )
    return ok(
        {
            "status": status,
            "count": len(items),
            "companies": [_public_view(item, full=True) for item in items],
        }
    )


@router.route("GET", "/companies/{id}/members")
def list_company_members(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Companies", "Admins")
    company_id = path_param(event, "id")
    membership = assert_can_read_company(caller, company_id)
    members = dynamo.query_all(
        dynamo.members(),
        key_condition=Key("companyId").eq(company_id),
        limit=200,
    )
    return ok(
        {
            "companyId": company_id,
            "role": membership["role"],
            "members": dynamo.from_dynamo(members),
        }
    )


@router.route("POST", "/companies/{id}/members")
def invite_company_member(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Companies")
    company_id = path_param(event, "id")
    membership = team.require_team_write(caller, company_id)
    if membership.get("role") != team.OWNER:
        raise ForbiddenError("Only an Owner can invite company members.")

    body = parse_body(event)
    errors = Errors()
    invited_email = require_email(errors, body, "email")
    role = require_enum(errors, body, "role", team.ROLES)
    errors.raise_if_any()

    company = get_company(company_id)
    created_invite = team.create_invitation(
        company_id,
        invited_email,
        role,
        caller.user_id,
    )
    raw_token = created_invite["rawToken"]
    base_url = config.TEAM_INVITATION_BASE_URL.rstrip("/")
    accept_path = f"/team-invitations/{raw_token}/accept"
    accept_url = f"{base_url}{accept_path}" if base_url else accept_path

    email.send_team_invitation(
        invited_email,
        company_name=company.get("companyName", "your company"),
        inviter_name=caller.name or caller.email,
        role=role,
        accept_url=accept_url,
    )

    invitation = created_invite["invitation"]
    return created(
        {
            "invitation": {
                "invitationId": invitation["invitationId"],
                "companyId": invitation["companyId"],
                "email": invitation["invitedEmail"],
                "role": invitation["role"],
                "status": invitation["status"],
                "expiresAt": invitation["expiresAt"],
            }
        }
    )


@router.route("POST", "/team-invitations/{token}/accept")
def accept_team_invitation(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    token = path_param(event, "token")
    result = team.accept_invitation(token, caller)
    try:
        cognito.admin_add_company_group(
            username=caller.email,
        )
    except cognito.CognitoUnavailableError as exc:
        raise ConflictError(str(exc))
    return ok(
        {
            "companyId": result["companyId"],
            "member": result["member"],
        }
    )


@router.route("GET", "/me/companies")
def list_my_companies(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    memberships = dynamo.query_all(
        dynamo.members(),
        key_condition=Key("userId").eq(caller.user_id),
        index_name="UserMembershipIndex",
        limit=20,
    )
    active = [item for item in memberships if item.get("status") == team.ACTIVE]
    companies = []
    for membership in active:
        company = get_company(str(membership["companyId"]))
        public = _public_view(company, full=True)
        public["membershipRole"] = membership["role"]
        companies.append(public)
    return ok({"companies": companies})


@router.route("PATCH", "/companies/{id}/members/{userId}")
def change_company_member(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Companies")
    company_id = path_param(event, "id")
    target_user_id = path_param(event, "userId")
    membership = team.require_team_write(caller, company_id)
    if membership.get("role") != team.OWNER:
        raise ForbiddenError("Only an Owner can change company members.")

    body = parse_body(event)
    errors = Errors()
    role = require_enum(errors, body, "role", team.ROLES)
    errors.raise_if_any()

    member = team.change_member_role(company_id, target_user_id, role)
    return ok({"member": dynamo.from_dynamo(member)})


@router.route("DELETE", "/companies/{id}/members/{userId}")
def remove_company_member(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    caller.require("Companies")
    company_id = path_param(event, "id")
    target_user_id = path_param(event, "userId")
    membership = team.require_team_write(caller, company_id)
    if membership.get("role") != team.OWNER:
        raise ForbiddenError("Only an Owner can remove company members.")

    member = team.remove_member(company_id, target_user_id)
    return ok({"member": dynamo.from_dynamo(member)})


def _apply(
    company_id: str,
    changes: Dict[str, Any],
    remove_fields: Optional[List[str]] = None,
) -> Dict[str, Any]:
    expression, names, values = dynamo.build_update(changes)
    if remove_fields:
        aliases = []
        for index, field in enumerate(remove_fields):
            alias = f"#r{index}"
            names[alias] = field
            aliases.append(alias)
        expression = f"{expression} REMOVE " + ", ".join(aliases)
    return dynamo.organisations().update_item(
        Key={"organisationId": company_id},
        UpdateExpression=expression,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
        ReturnValues="ALL_NEW",
    )["Attributes"]


def _unpublish_active_postings(company_id: str) -> int:
    """FR-3.5. Every published posting of a suspended account comes down."""
    postings: List[Dict[str, Any]] = dynamo.query_all(
        dynamo.jobs(),
        key_condition=Key("companyId").eq(company_id),
        index_name="CompanyIndex",
        limit=500,
    )
    changed = 0
    for posting in postings:
        if posting.get("postingStatus") != "PUBLISHED":
            continue
        dynamo.jobs().update_item(
            Key={"jobId": posting["jobId"]},
            UpdateExpression="SET postingStatus = :closed, unpublishedAt = :now",
            ExpressionAttributeValues={":closed": "CLOSED", ":now": now_iso()},
        )
        changed += 1
    return changed


def _announce_verification(company: Dict[str, Any], target: str, note: str) -> None:
    """FR-3.7 and FR-12.1. The record is written whether or not the email lands."""
    wording = {
        VERIFIED: "Your company account has been verified. You can publish postings now.",
        REJECTED: "Your company verification request was not approved.",
        SUSPENDED: "Your company account has been suspended and your postings are no longer visible.",
        PENDING: "Your company account is waiting for review.",
    }[target]
    if note:
        wording = f"{wording} Note from the reviewer: {note}"

    notifications.record(
        company["companyId"], notifications.VERIFICATION_RESULT, wording, "/dashboard"
    )
    email.send(
        company.get("contactEmail", ""),
        f"Verification update for {company.get('companyName', 'your company')}",
        wording,
    )


def _public_view(company: Dict[str, Any], *, full: bool) -> Dict[str, Any]:
    view = {
        "companyId": company.get("companyId"),
        "companyName": company.get("companyName"),
        "companyWebsiteUrl": company.get("companyWebsiteUrl"),
        "googleMapsUrl": company.get("googleMapsUrl"),
        "officeAddress": company.get("officeAddress"),
        "verificationStatus": company.get("verificationStatus"),
    }
    if full:
        view.update(
            {
                "contactEmail": company.get("contactEmail"),
                "rccmNumber": company.get("rccmNumber"),
                "niu": company.get("niu"),
                "verifiedAt": company.get("verifiedAt"),
                "verifiedBy": company.get("verifiedBy"),
                "moderationNote": company.get("moderationNote"),
                # FR-9.8. The admin screen shows why each earlier decision was
                # taken, which is the whole point of keeping the history.
                "moderationHistory": company.get("moderationHistory"),
                "createdByAdmin": company.get("createdByAdmin"),
                "createdAt": company.get("createdAt"),
                "preScreenStatus": company.get("preScreenStatus", "NOT_RUN"),
                "preScreenFindings": company.get("preScreenFindings", []),
            }
        )
    return {k: v for k, v in view.items() if v is not None}


def _require_verification_read(caller, company_id: str) -> None:
    if caller.is_admin:
        return
    membership = team.require_team_read(caller, company_id)
    if membership.get("role") != team.OWNER:
        raise ForbiddenError(
            "Only a platform admin or company Owner can read verification documents."
        )


lambda_handler = api_handler(router)
