import pytest

from .conftest import PASSWORD


@pytest.mark.parametrize(
    ("who", "role"), [("priya", "learner"), ("suresh", "instructor"), ("office", "office")]
)
def test_each_role_logs_in_and_learns_its_role(who, role, api, request):
    user = request.getfixturevalue(who)

    response = api.post("/api/login", {"email": user.email, "password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["role"] == role
    assert response.json()["token"]


def test_email_can_be_typed_in_any_case(priya, api):
    response = api.post("/api/login", {"email": " Priya@Example.COM ", "password": PASSWORD})

    assert response.status_code == 200


@pytest.mark.parametrize(
    ("email", "password"),
    [("priya@example.com", "wrong"), ("nobody@example.com", PASSWORD)],
)
def test_wrong_email_or_password_gets_the_same_refusal(email, password, priya, api):
    response = api.post("/api/login", {"email": email, "password": password})

    assert response.status_code == 401
    assert response.json() == {
        "code": "NOT_LOGGED_IN",
        "message": "That email and password don't match. Check both and try again.",
        "options": [],
    }


def test_someone_made_inactive_cannot_log_in_or_keep_using_their_token(priya, api, log_in):
    client = log_in(priya)
    priya.is_active = False
    priya.save()

    assert api.post("/api/login", {"email": priya.email, "password": PASSWORD}).status_code == 401
    assert client.get("/api/me").status_code == 401


def test_missing_password_names_the_field(api, db):
    response = api.post("/api/login", {"email": "priya@example.com"})

    assert response.status_code == 422
    assert response.json() == {
        "code": "INVALID",
        "message": "This field is required.",
        "options": [],
        "field": "password",
    }


def test_me_says_who_is_logged_in(priya, suresh, office, log_in):
    assert log_in(priya).get("/api/me").json() == {
        "id": str(priya.id),
        "email": "priya@example.com",
        "role": "learner",
        "learner": {"id": str(priya.person_id), "name": "Priya"},
        "instructor": None,
    }
    assert log_in(suresh).get("/api/me").json() == {
        "id": str(suresh.id),
        "email": "suresh@example.com",
        "role": "instructor",
        "learner": None,
        "instructor": {"id": str(suresh.instructor_id), "name": "Suresh"},
    }
    assert log_in(office).get("/api/me").json() == {
        "id": str(office.id),
        "email": "office@example.com",
        "role": "office",
        "learner": None,
        "instructor": None,
    }
