"""Tests go through the HTTP API. Only the clock and the mailer are replaced.

pytest-django captures email by itself: use its `mailoutbox` fixture.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from rest_framework.test import APIClient

from accounts.models import Role, User
from common import clock as app_clock
from instructors.models import Instructor
from learners.models import Person

PASSWORD = "correct horse battery"
IST = ZoneInfo("Asia/Kolkata")


class FakeClock:
    """Starts on the demo's Monday, 6:15 AM, and moves only when told to."""

    def __init__(self):
        self.time = datetime(2027, 1, 11, 6, 15, tzinfo=IST)

    def now(self):
        return self.time

    def set(self, time):
        self.time = time

    def advance(self, **delta):
        self.time += timedelta(**delta)


@pytest.fixture(autouse=True)
def clock():
    fake = FakeClock()
    previous = app_clock.replace(fake)
    yield fake
    app_clock.replace(previous)


@pytest.fixture
def api():
    """A client nobody has logged in to."""
    return APIClient()


@pytest.fixture
def log_in():
    """Log in through the API and return that user's client."""

    def _log_in(user):
        client = APIClient()
        response = client.post("/api/login", {"email": user.email, "password": PASSWORD})
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['token']}")
        return client

    return _log_in


@pytest.fixture
def priya(db):
    person = Person.objects.create(name="Priya", phone="+919800000012")
    return User.objects.create_user("priya@example.com", PASSWORD, Role.LEARNER, person=person)


@pytest.fixture
def rohan(db):
    person = Person.objects.create(name="Rohan", phone="+919800000031")
    return User.objects.create_user("rohan@example.com", PASSWORD, Role.LEARNER, person=person)


@pytest.fixture
def suresh(db):
    instructor = Instructor.objects.create(name="Suresh")
    return User.objects.create_user(
        "suresh@example.com", PASSWORD, Role.INSTRUCTOR, instructor=instructor
    )


@pytest.fixture
def office(db):
    return User.objects.create_user("office@example.com", PASSWORD, Role.OFFICE)
