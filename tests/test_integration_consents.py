from conftest import call
from test_integration_applications import APPLICANT, auth_handler, jobs_handler, posting, upload_cv, submit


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

