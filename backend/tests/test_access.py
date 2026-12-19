import pytest


@pytest.mark.parametrize("token", [None, "Bearer not-a-real-token"])
def test_no_login_gets_not_logged_in(token, api, priya):
    if token:
        api.credentials(HTTP_AUTHORIZATION=token)

    for path in ("/api/me", f"/api/learners/{priya.person_id}/profile"):
        response = api.get(path)

        assert response.status_code == 401
        assert response.json() == {
            "code": "NOT_LOGGED_IN",
            "message": "Log in to continue.",
            "options": [],
        }


def test_wrong_role_gets_not_allowed(suresh, priya, log_in):
    response = log_in(suresh).get(f"/api/learners/{priya.person_id}/profile")

    assert response.status_code == 403
    assert response.json() == {
        "code": "NOT_ALLOWED",
        "message": "You don't have access to this.",
        "options": [],
    }


def test_learner_and_office_can_read_the_learners_profile(priya, office, log_in):
    expected = {
        "id": str(priya.person_id), "name": "Priya", "phone": "+919800000012",
        "pickup_address": "", "pickup_area": "", "woman_instructor_must": False,
        "availability": [], "lesson_warnings": [],
    }

    for user in (priya, office):
        response = log_in(user).get(f"/api/learners/{priya.person_id}/profile")
        assert response.status_code == 200
        assert response.json() == expected


def test_learner_cannot_read_another_learners_data(priya, rohan, log_in):
    response = log_in(priya).get(f"/api/learners/{rohan.person_id}/profile")

    assert response.status_code == 403
    assert response.json()["code"] == "NOT_ALLOWED"
    assert "Rohan" not in response.content.decode()


def test_learner_cannot_tell_which_other_learners_exist(priya, log_in):
    response = log_in(priya).get("/api/learners/999999/profile")

    assert response.status_code == 403


def test_office_asking_for_a_learner_who_does_not_exist(office, log_in):
    response = log_in(office).get("/api/learners/999999/profile")

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"
