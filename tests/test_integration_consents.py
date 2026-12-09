from conftest import call
from test_integration_applications import APPLICANT, auth_handler, jobs_handler, posting, upload_cv, submit, company_handler


def test_profile_consents_are_independent_and_timestamped(aws):
    _, initial = call(auth_handler(), "GET", "/profile", user="person", groups=APPLICANT)
    assert initial["profile"]["consents"] == {
        "discoverable": False, "representedByPartner": False, "aiScoring": False
    }
    prior = initial["profile"]["consents"]
    for field in ("discoverable", "representedByPartner", "aiScoring"):
        _, updated = call(auth_handler(), "PATCH", "/profile/consents", user="person", groups=APPLICANT, body={field: True})
        consents = updated["profile"]["consents"]
        assert consents[field] is True
        assert all(consents[name] == prior[name] for name in ("discoverable", "representedByPartner", "aiScoring") if name != field)
        assert consents[field + "At"]
        prior = consents


def test_applicant_cannot_change_another_profiles_consents(aws):
    call(auth_handler(), "GET", "/profile", user="victim", groups=APPLICANT)
    status, _ = call(auth_handler(), "PATCH", "/profile/consents", user="attacker", groups=APPLICANT, body={"discoverable": True, "userId": "victim"})
    assert status == 400
    _, victim = call(auth_handler(), "GET", "/profile", user="victim", groups=APPLICANT)
    assert victim["profile"]["consents"]["discoverable"] is False


def test_ai_opt_out_removes_scores_and_keeps_pipeline_application(aws, posting):
    _, upload = upload_cv(job_id=posting)
    _, response = submit(posting, cv_key=upload["s3Key"])
    application_id = response["application"]["applicationId"]
    from common import dynamo
    dynamo.applications().update_item(Key={"applicationId": application_id}, UpdateExpression="SET matchScore = :score, matchStrengths = :empty, matchScoreModelId = :model", ExpressionAttributeValues={":score": 81, ":empty": [], ":model": "test"})
    call(auth_handler(), "PATCH", "/profile/consents", user="app_1", groups=APPLICANT, body={"aiScoring": False})
    stored = dynamo.applications().get_item(Key={"applicationId": application_id})["Item"]
    assert "matchScore" not in stored
    assert stored["status"] == "SUBMITTED"
    status, pipeline = call(jobs_handler(), "GET", "/jobs/{id}/applications", user="co_1", groups=("Companies",), path={"id": posting})
    assert status == 200 and pipeline["applications"][0]["applicationId"] == application_id
    assert "matchScore" not in response["application"]


def test_new_application_while_opted_out_is_unscored(aws, posting):
    from common import dynamo
    from common.ids import job_id

    call(auth_handler(), "PATCH", "/profile/consents", user="app_1", groups=APPLICANT, body={"aiScoring": False})
    original = dynamo.jobs().get_item(Key={"jobId": posting})["Item"]
    second_job = dict(original, jobId=job_id(), title="Second opportunity")
    dynamo.jobs().put_item(Item=second_job)
    _, upload = upload_cv(job_id=second_job["jobId"])
    status, payload = submit(second_job["jobId"], cv_key=upload["s3Key"])
    assert status == 202
    assert "matchScore" not in payload["application"]
    stored = dynamo.applications().get_item(Key={"applicationId": payload["application"]["applicationId"]})["Item"]
    assert "matchScore" not in stored
    assert "matchScoreState" not in stored


def test_company_discovery_returns_only_applicants_who_opted_in(aws, posting):
    from common import dynamo

    call(auth_handler(), "GET", "/profile", user="visible", groups=APPLICANT)
    call(auth_handler(), "POST", "/profile", user="visible", groups=APPLICANT, body={"fullName": "Visible Person", "skills": ["Python"]})
    call(auth_handler(), "PATCH", "/profile/consents", user="visible", groups=APPLICANT, body={"discoverable": True})
    call(auth_handler(), "GET", "/profile", user="private", groups=APPLICANT)
    call(auth_handler(), "POST", "/profile", user="private", groups=APPLICANT, body={"fullName": "Private Person", "skills": ["Python"]})
    status, result = call(jobs_handler(), "GET", "/applicants/discover", user="co_1", groups=("Companies",), query={"skill": "python"})
    assert status == 200
    assert [row["applicantId"] for row in result["applicants"]] == ["visible"]
    assert "email" not in result["applicants"][0]
