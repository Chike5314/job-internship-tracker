"""Profile and CV library.

Routes
    GET    /profile
    POST   /profile
    POST   /profile/upload-url
    POST   /profile/cvs
    GET    /profile/cvs
    GET    /profile/cvs/{cvId}/suggestions
    PATCH  /profile/suggestions/accept
    PATCH  /profile/consents

FR-1.6 is handled here rather than in a Cognito trigger. The first authenticated
call from an account finds no record and creates one, which covers applicants
arriving through Google federation as well as those who signed up with a
password.

FR-2.11 and FR-18.4. Three separate profile consents: discoverable (profile
visibility), representedByPartner (talent partner representation), and aiScoring
(application AI scoring). Applicants can opt out of any consent at any time.

FR-2.9 and FR-17.4. Parsed CV details are offered as suggestions; only the
items the applicant explicitly accepts are written to the profile, and unrelated
profile fields are left untouched.
"""
from typing import Any, Dict, List

from boto3.dynamodb.conditions import Key

from common import config, dynamo, parsing, storage
from common.auth import Caller, get_caller
from common.errors import NotFoundError, ValidationError
from common.ids import cv_id
from common.responses import created, ok
from common.router import Router, api_handler, parse_body, path_param
from common.time_utils import now_iso
from common.validation import (
    Errors,
    optional_string,
    optional_string_list,
    require_enum,
    require_string,
    validate_upload_request,
)

router = Router("auth-service")

# What a caller may ask for an upload URL for on the profile route. The
# application route in application_service covers everything written for one
# specific posting.
PROFILE_UPLOAD_KINDS = {"cv", "transcript", "profilePicture"}
DEGREE_LEVELS = {"HND", "BACHELORS", "MASTERS", "DOCTORATE", "OTHER"}

# Profile fields that can be populated from parsed CV suggestions.
_SUGGESTABLE_FIELDS = {"skills", "phone", "fullName"}

# Consent fields that applicants can control independently.
CONSENT_FIELDS = {"discoverable", "representedByPartner", "aiScoring"}
CONSENT_DEFAULTS = {
    "discoverable": False,
    "representedByPartner": False,
    "aiScoring": False,
}
CONSENT_TIMESTAMP_FIELDS = {
    "discoverable": "discoverableAt",
    "representedByPartner": "representedByPartnerAt",
    "aiScoring": "aiScoringAt",
}
APPLICATION_SCORE_FIELDS = (
    "matchScore",
    "matchStrengths",
    "matchGaps",
    "matchScoreModelId",
    "matchScorePromptVersion",
    "matchScoredAt",
)
def _ensure_user_record(caller: Caller) -> Dict[str, Any]:
    """FR-1.6. Create the Users record the first time this account is seen."""
    table = dynamo.users()
    existing = table.get_item(Key={"userId": caller.user_id}).get("Item")
    if existing:
        return existing

    item = {
        "userId": caller.user_id,
        "email": caller.email,
        "role": "ADMIN" if caller.is_admin else "APPLICANT",
        "fullName": caller.name or caller.email.split("@")[0],
        "cvs": [],
        "consents": dict(CONSENT_DEFAULTS),
        "createdAt": now_iso(),
    }
    item["discoveryStatus"] = "CLOSED"
    table.put_item(Item=item, ConditionExpression="attribute_not_exists(userId)")
    return item


@router.route("GET", "/profile")
def get_profile(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    caller = get_caller(event)
    profile = _ensure_user_record(caller)
    return ok({"profile": _presentable(profile)})


@router.route("POST", "/profile")
def upsert_profile(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-2.1 and FR-2.2.

    Academic details sit here as optional fields. They are only ever enforced at
    the moment an applicant applies to a posting that asks for them, which is
    what keeps a working professional from being asked for a transcript.
    """
    caller = get_caller(event)
    body = parse_body(event)
    errors = Errors()

    existing = _ensure_user_record(caller)
    changes: Dict[str, Any] = {}

    full_name = optional_string(body, "fullName", max_length=120)
    if full_name:
        changes["fullName"] = full_name
    phone = optional_string(body, "phone", max_length=32)
    if phone is not None:
        changes["phone"] = phone

    skills = optional_string_list(body, "skills", limit=40)
    if skills is not None:
        changes["skills"] = skills

    academic = body.get("academicInfo")
    if isinstance(academic, dict):
        degree_level = None
        if academic.get("degreeLevel"):
            degree_level = require_enum(errors, academic, "degreeLevel", DEGREE_LEVELS)
        changes["academicInfo"] = {
            k: v
            for k, v in {
                "schoolName": optional_string(academic, "schoolName", max_length=200),
                "fieldOfStudy": optional_string(academic, "fieldOfStudy", max_length=200),
                "degreeLevel": degree_level,
            }.items()
            if v
        }

    # A key sent back by the client has to be one issued to this same caller,
    # otherwise an account could claim somebody else's document.
    for field, kind in (("profilePicUrl", "profilePicture"), ("transcriptS3Key", "transcript")):
        key = optional_string(body, field, max_length=512)
        if key:
            storage.assert_key_owned_by(key, caller.user_id)
            changes[field] = key

    errors.raise_if_any()

    if not changes:
        return ok({"profile": _presentable(existing)})

    expression, names, values = dynamo.build_update(changes)
    updated = dynamo.users().update_item(
        Key={"userId": caller.user_id},
        UpdateExpression=expression,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
        ReturnValues="ALL_NEW",
    )["Attributes"]
    return ok({"profile": _presentable(updated)})


@router.route("POST", "/profile/upload-url")
def profile_upload_url(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-5.4 and FR-5.5. A presigned PUT scoped to one generated key."""
    caller = get_caller(event)
    body = parse_body(event)
    errors = Errors()

    kind = require_enum(errors, body, "documentKind", PROFILE_UPLOAD_KINDS)
    file_info = validate_upload_request(
        errors,
        body,
        image_allowed=body.get("documentKind") == "profilePicture",
        max_bytes=config.MAX_UPLOAD_BYTES,
    )
    errors.raise_if_any()

    key = storage.build_key(caller.user_id, kind, file_info["fileName"])
    presigned = storage.presigned_upload(key, body.get("contentType"))

    # FR-2.7. The library entry is written by POST /profile/cvs once the upload
    # has landed, not here. Writing it at this point recorded every CV the
    # moment a URL was asked for, so an upload that failed or was abandoned left
    # an entry pointing at an object that was never created, and the applicant
    # was offered it for reuse on their next application.
    if kind == "cv":
        presigned["cv"] = {
            "label": optional_string(body, "label", max_length=120)
            or file_info["fileName"],
            "s3Key": key,
        }

    return created(presigned)


@router.route("POST", "/profile/cvs")
def confirm_cv_upload(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-2.7. Records a CV in the library, after its upload has landed.

    A presigned PUT goes straight from the browser to S3, so this call is the
    only way the API learns the transfer happened. It does not take the client's
    word for it: the object is checked before anything is written, which is what
    keeps an abandoned upload out of the library.

    Safe to call again. A retry that names the same key confirms to the same
    entry rather than adding a second one, because a browser retrying an upload
    it is unsure about is the normal case rather than an error.
    """
    caller = get_caller(event)
    caller.require("Applicants")
    body = parse_body(event)
    errors = Errors()
    key = require_string(errors, body, "s3Key", max_length=1024) or ""
    errors.raise_if_any()

    storage.assert_key_owned_by(key, caller.user_id)
    if not storage.object_exists(key):
        raise ValidationError(
            "That upload has not arrived yet. Finish it and try again.",
            {"s3Key": "No object at that key."},
        )

    profile = _ensure_user_record(caller)
    existing = list(profile.get("cvs") or [])
    for entry in existing:
        if entry.get("s3Key") == key:
            return ok({"cv": dynamo.from_dynamo(_cv_view(entry))})

    entry = {
        "cvId": cv_id(),
        "label": optional_string(body, "label", max_length=120) or key.rsplit("/", 1)[-1],
        "s3Key": key,
        "uploadedAt": now_iso(),
    }

    # FR-17.4 and FR-17.6. Parse the CV in the confirmation step so parsed
    # details are available as suggestions. A failure to parse does not block
    # the upload: the CV is recorded and suggestions are simply absent.
    parsed = parsing.parse_document(key)
    if parsed:
        entry["parsedSuggestions"] = parsed

    dynamo.users().update_item(
        Key={"userId": caller.user_id},
        UpdateExpression="SET cvs = list_append(if_not_exists(cvs, :empty), :entry)",
        ExpressionAttributeValues={":empty": [], ":entry": [entry]},
    )
    return created({"cv": dynamo.from_dynamo(_cv_view(entry))})


@router.route("GET", "/profile/cvs")
def list_cvs(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-2.7.

    This is the upload history shown back to the applicant, newest first. There
    is no version chain and no default: every application asks for a CV, and an
    earlier upload is offered alongside as a shortcut.
    """
    caller = get_caller(event)
    caller.require("Applicants", "Admins")
    profile = _ensure_user_record(caller)

    entries: List[Dict[str, Any]] = list(profile.get("cvs") or [])
    entries.sort(key=lambda item: item.get("uploadedAt", ""), reverse=True)
    recent = entries[: config.CV_REUSE_LIMIT]

    cvs = []
    for entry in recent:
        view = _cv_view(entry)
        view["downloadUrl"] = storage.presigned_download(entry["s3Key"])
        cvs.append(view)
    return ok({"cvs": cvs, "totalUploaded": len(entries)})


# ----------------------------------------------------------------------
# CV parsing suggestions (FR-2.9, FR-17.4)
# ----------------------------------------------------------------------


def _find_cv_entry(profile: Dict[str, Any], cv_id_value: str) -> Dict[str, Any]:
    """Locate a CV entry on the caller's profile by cvId."""
    for entry in profile.get("cvs") or []:
        if entry.get("cvId") == cv_id_value:
            return entry
    raise NotFoundError("That CV is not in your library.")


def _build_suggestions(
    parsed: Dict[str, Any], accepted: Dict[str, List[str]]
) -> List[Dict[str, Any]]:
    """Turn a parsed CV result into per-item suggestions the applicant can accept.

    Each skill is its own item so the applicant can accept skills one at a time.
    A single phone number is offered as one item. Email addresses from the CV are
    never suggested: the account email is the identity anchor and is not changed
    through profile suggestions.
    """
    accepted_skills = set(accepted.get("skills", []))
    accepted_phone = accepted.get("phone")
    suggestions: List[Dict[str, Any]] = []

    for skill in parsed.get("skills", []) or []:
        if skill in accepted_skills:
            continue
        suggestions.append(
            {"field": "skills", "item": skill, "suggestedValue": skill, "accepted": False}
        )

    phones = parsed.get("phones", []) or []
    if phones and phones[0] != accepted_phone:
        suggestions.append(
            {"field": "phone", "suggestedValue": phones[0], "accepted": False}
        )

    return suggestions


def _accept_suggestion_on_profile(
    profile: Dict[str, Any], suggestion: Dict[str, Any]
) -> Dict[str, Any]:
    """Apply one accepted suggestion to the profile, touching only that field.

    Returns the updated profile dict with only the targeted field changed.
    """
    field = suggestion["field"]
    value = suggestion["value"]

    if field == "skills":
        existing = list(profile.get("skills") or [])
        if value not in existing:
            existing.append(value)
        profile["skills"] = existing[:40]
    elif field == "phone":
        profile["phone"] = value
    elif field == "fullName":
        profile["fullName"] = value

    return profile


@router.route("GET", "/profile/cvs/{cvId}/suggestions")
def get_cv_suggestions(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-2.9, FR-17.4. Return parsed CV details as per-item suggestions.

    Suggestions the applicant has already accepted are excluded, so the same
    item is never offered twice. The response carries the current profile so the
    client can show accepted values beside pending suggestions.
    """
    caller = get_caller(event)
    caller.require("Applicants")
    cv_id_value = path_param(event, "cvId")

    profile = _ensure_user_record(caller)
    entry = _find_cv_entry(profile, cv_id_value)

    parsed = entry.get("parsedSuggestions") or {}
    accepted = entry.get("suggestionsAccepted") or {}
    suggestions = _build_suggestions(parsed, accepted)

    return ok(
        {
            "cvId": cv_id_value,
            "suggestions": suggestions,
            "profile": _presentable(profile),
        }
    )


@router.route("PATCH", "/profile/suggestions/accept")
def accept_suggestions(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-17.4. Accept specific suggestions, writing only the accepted fields.

    Each accepted item updates exactly one field on the profile. Unreviewed or
    rejected suggestions leave the profile untouched. Accepted items are recorded
    on the CV entry so they are not re-offered.
    """
    caller = get_caller(event)
    caller.require("Applicants")
    body = parse_body(event)
    errors = Errors()

    cv_id_value = require_string(errors, body, "cvId", max_length=1024)
    accepted_items = body.get("accepted")
    if not isinstance(accepted_items, list):
        errors.add("accepted", "Send a list of accepted suggestions.")
    errors.raise_if_any()

    profile = _ensure_user_record(caller)
    entry = _find_cv_entry(profile, cv_id_value)

    accepted = dict(entry.get("suggestionsAccepted") or {})
    parsed = entry.get("parsedSuggestions") or {}
    changes: Dict[str, Any] = {}

    for item in accepted_items:
        if not isinstance(item, dict):
            errors.add("accepted", "Each accepted item must be an object.")
            continue

        field = str(item.get("field", ""))
        value = item.get("value")
        if field not in _SUGGESTABLE_FIELDS:
            errors.add("accepted", f"Field {field} is not suggestable.")
            continue
        if value in (None, ""):
            errors.add("accepted", f"Field {field} needs a value.")
            continue

        # Track acceptance per field.
        field_accepted = list(accepted.get(field, []))
        if value not in field_accepted:
            field_accepted.append(value)
        accepted[field] = field_accepted

        # Patch only this field on the profile.
        _accept_suggestion_on_profile(
            profile, {"field": field, "value": value}
        )
        changes[field] = profile.get(field)

    errors.raise_if_any()

    # Persist accepted suggestions on the CV entry so they are not re-offered.
    cv_entries = list(profile.get("cvs") or [])
    for index, cv_entry in enumerate(cv_entries):
        if cv_entry.get("cvId") == cv_id_value:
            cv_entry["suggestionsAccepted"] = accepted
            cv_entries[index] = cv_entry
            break

    # Update the profile with only the changed fields plus the updated CV list.
    update_changes: Dict[str, Any] = {"cvs": cv_entries}
    update_changes.update(changes)

    expression, names, values = dynamo.build_update(update_changes)
    names["#cvs"] = "cvs"
    values[":expectedUserId"] = caller.user_id
    dynamo.users().update_item(
        Key={"userId": caller.user_id},
        UpdateExpression=expression,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
        ConditionExpression="userId = :expectedUserId",
        ReturnValues="ALL_NEW",
    )

    return ok({"profile": _presentable(profile), "accepted": changes})


# ----------------------------------------------------------------------
# Profile consent management (FR-2.11, FR-18.6)
# ----------------------------------------------------------------------
def _update_one_consent(applicant_id: str, field: str, value: bool) -> Dict[str, Any]:
    table = dynamo.users()
    timestamp = now_iso()
    consents = dict(CONSENT_DEFAULTS)
    consents[field] = value
    consents[CONSENT_TIMESTAMP_FIELDS[field]] = timestamp

    try:
        return table.update_item(
            Key={"userId": applicant_id},
            UpdateExpression=(
                "SET #consents = :consents"
                + (", #discovery = :discovery" if field == "discoverable" else "")
            ),
            ConditionExpression="attribute_not_exists(#consents)",
            ExpressionAttributeNames={
                "#consents": "consents",
                **({"#discovery": "discoveryStatus"} if field == "discoverable" else {}),
            },
            ExpressionAttributeValues={
                ":consents": consents,
                **({":discovery": "OPEN" if value else "CLOSED"} if field == "discoverable" else {}),
            },
            ReturnValues="ALL_NEW",
        )["Attributes"]
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        return table.update_item(
            Key={"userId": applicant_id},
            UpdateExpression=(
                "SET #consents.#field = :value, #consents.#timestamp = :timestamp"
                + (", #discovery = :discovery" if field == "discoverable" else "")
            ),
            ConditionExpression="attribute_exists(userId)",
            ExpressionAttributeNames={
                "#consents": "consents",
                "#field": field,
                "#timestamp": CONSENT_TIMESTAMP_FIELDS[field],
                **({"#discovery": "discoveryStatus"} if field == "discoverable" else {}),
            },
            ExpressionAttributeValues={
                ":value": value,
                ":timestamp": timestamp,
                **({":discovery": "OPEN" if value else "CLOSED"} if field == "discoverable" else {}),
            },
            ReturnValues="ALL_NEW",
        )["Attributes"]


def _remove_application_scores(applicant_id: str) -> None:
    """Remove only match-score data, preserving each application and its state."""
    applications = dynamo.query_all(
        dynamo.applications(),
        key_condition=Key("applicantId").eq(applicant_id),
        index_name="ApplicantIndex",
        page_cap=1_000_000,
    )
    names = {f"#score{index}": field for index, field in enumerate(APPLICATION_SCORE_FIELDS)}
    remove_fields = ", ".join(names)
    for application in applications:
        dynamo.applications().update_item(
            Key={"applicationId": application["applicationId"]},
            UpdateExpression=f"REMOVE {remove_fields}",
            ConditionExpression="applicantId = :applicantId",
            ExpressionAttributeNames=names,
            ExpressionAttributeValues={":applicantId": applicant_id},
        )


@router.route("PATCH", "/profile/consents")
def update_consents(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """FR-2.11 and FR-18.6. Update only the consent choices supplied."""
    caller = get_caller(event)
    caller.require("Applicants")
    body = parse_body(event)
    errors = Errors()

    for field in body:
        if field not in CONSENT_FIELDS:
            errors.add(field, "This consent cannot be changed here.")
        elif not isinstance(body[field], bool):
            errors.add(field, "Must be true or false.")
    if not body:
        errors.add("consents", "Choose at least one consent to update.")
    errors.raise_if_any()

    _ensure_user_record(caller)
    profile: Dict[str, Any] = {}
    for field, value in body.items():
        profile = _update_one_consent(caller.user_id, field, value)
        if field == "aiScoring" and value is False:
            _remove_application_scores(caller.user_id)

    return ok({"profile": _presentable(profile)})


def _presentable(profile: Dict[str, Any]) -> Dict[str, Any]:
    """S3 keys never leave the API as keys.

    Section 5.1 requires the dashboard to receive a presigned URL rather than an
    object key, so the key is swapped for one here at the moment it is needed.
    """
    shown = {k: v for k, v in profile.items() if k not in ("profilePicUrl", "transcriptS3Key")}
    consents = dict(CONSENT_DEFAULTS)
    consents.update(profile.get("consents") or {})
    shown["consents"] = consents
    if profile.get("profilePicUrl"):
        shown["profilePictureUrl"] = storage.presigned_download(profile["profilePicUrl"])
    if profile.get("transcriptS3Key"):
        shown["hasTranscript"] = True
        shown["transcriptUrl"] = storage.presigned_download(profile["transcriptS3Key"])
    shown["cvCount"] = len(profile.get("cvs") or [])
    shown.pop("cvs", None)
    return shown


def _cv_view(entry: Dict[str, Any]) -> Dict[str, Any]:
    """Return a CV library entry without its private S3 object key."""
    return {key: value for key, value in entry.items() if key != "s3Key"}


lambda_handler = api_handler(router)
