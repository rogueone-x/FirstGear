"""A learner's first email to set a password, and sending another, at the HTTP seam."""

import pytest

from accounts import invitations
from accounts.models import Invitation, User

PASSWORD = "purple turtle bicycle 439"


@pytest.fixture
def invited(office, log_in, mailoutbox):
    """Office, and the path of a learner's invitation that has just been sent."""
    from learners.models import Person

    person = Person.objects.create(name="Asha", phone="+919810000001")
    user = User.objects.create(
        email="asha@example.com", role="learner", person=person, password="!unusable"
    )
    user.set_unusable_password()
    user.save()
    assert invitations.invite(user)
    return log_in(office), f"/api/learners/{person.pk}/invitation", mailoutbox


def token(email):
    return email.body.split("/set-password#")[1].strip()


def use(api, value):
    api.credentials()
    return api.post("/api/set-password", {"token": value, "password": PASSWORD}).status_code


def test_state_never_holds_the_link(invited):
    client, path, emails = invited
    response = client.get(path)
    assert response.json()["email_status"] == "sent"
    assert response.json()["activated"] is False
    assert token(emails[0]) not in response.content.decode()


def test_only_the_newest_link_works_and_once(invited):
    from rest_framework.test import APIClient

    client, path, emails = invited
    assert client.post(path + "/reissue").json()["email_status"] == "sent"
    assert use(APIClient(), token(emails[0])) == 422
    assert use(APIClient(), token(emails[1])) == 204
    assert use(APIClient(), token(emails[1])) == 422
    assert client.get(path).json()["activated"] is True
    assert client.post(path + "/reissue").json()["code"] == "ALREADY_ACTIVE"


def test_a_failed_email_can_be_retried(invited, monkeypatch):
    client, path, _ = invited
    monkeypatch.setattr(invitations, "send_email", lambda **_: False)
    assert client.post(path + "/reissue").json()["email_status"] == "failed"
    monkeypatch.undo()
    assert client.post(path + "/reissue").json()["email_status"] == "sent"


def test_an_expired_link_can_be_replaced(invited, clock):
    from rest_framework.test import APIClient

    client, path, emails = invited
    clock.advance(hours=24)
    assert client.get(path).json()["expired"] is True
    assert use(APIClient(), token(emails[0])) == 422
    assert client.post(path + "/reissue").json()["expired"] is False
    assert use(APIClient(), token(emails[1])) == 204


def test_reissuing_is_limited(invited):
    client, path, _ = invited
    for _ in range(4):
        assert client.post(path + "/reissue").status_code == 200
    assert client.post(path + "/reissue").status_code == 429
    assert client.get(path).json()["can_reissue"] is False
    assert Invitation.objects.count() == 5


def test_only_office(invited, priya, suresh, log_in):
    _, path, _ = invited
    for user in (priya, suresh):
        assert log_in(user).get(path).status_code == 403
        assert log_in(user).post(path + "/reissue").status_code == 403


def test_a_link_sent_before_this_was_recorded_still_works(invited):
    from rest_framework.test import APIClient

    Invitation.objects.all().delete()
    user = User.objects.get(email="asha@example.com")
    old = invitations.signer.sign_object([user.pk, user.created_at.timestamp()])
    assert use(APIClient(), old) == 204
