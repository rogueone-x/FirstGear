"""Every failure has the error shape in the API contract, including Django's own."""

import pytest

from accounts import views


@pytest.mark.parametrize("path", ["/api/nothing-here", "/api/login/", "/nothing"])
def test_unknown_path(path, api):
    response = api.get(path)

    assert response.status_code == 404
    assert response.json() == {
        "code": "NOT_FOUND",
        "message": "We couldn't find that.",
        "options": [],
    }


def test_wrong_method(api):
    response = api.get("/api/login")

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_body_that_is_not_json(api):
    response = api.post("/api/login", "{oops", content_type="application/json")

    assert response.status_code == 422
    assert response.json()["code"] == "INVALID"


def test_body_that_is_too_large(api):
    response = api.post("/api/login", {"email": "a@example.com", "password": "x" * 3_000_000})

    assert response.status_code == 422
    assert response.json()["code"] == "INVALID"


def test_address_we_do_not_serve(api):
    response = api.get("/api/me", headers={"host": "somewhere-else.example"})

    assert response.status_code == 422
    assert response.json()["code"] == "INVALID"


def test_asking_for_something_other_than_json(api, priya):
    response = api.post(
        "/api/login", {"email": "a@example.com", "password": "x"}, headers={"accept": "text/html"}
    )

    assert response.status_code == 422
    assert response.json()["code"] == "INVALID"


def test_a_crash_tells_the_user_nothing_internal(api, monkeypatch):
    def crash(*args, **kwargs):
        raise RuntimeError("secret detail")

    # The one exception to replacing only the clock and mailer: nothing real crashes on demand.
    monkeypatch.setattr(views, "authenticate", crash)
    api.raise_request_exception = False

    response = api.post("/api/login", {"email": "a@example.com", "password": "x"})

    assert response.status_code == 500
    assert response.json() == {
        "code": "SERVER_ERROR",
        "message": "Something went wrong on our side. Try again.",
        "options": [],
    }
