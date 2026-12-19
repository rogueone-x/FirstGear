from datetime import date, datetime, timedelta

import pytest

from automation.attention import AttentionItem, _rules, attention_rule
from courses.models import Course, Enrolment
from learners.models import Person
from licensing.models import Licence, RTOTest

from .conftest import IST

pytestmark = pytest.mark.django_db
TODAY = date(2027, 1, 11)


@pytest.fixture
def client(log_in, office):
    return log_in(office)


@pytest.fixture
def learner():
    person = Person.objects.create(name="Kiran", phone="+910000000001")
    course = Course.objects.create(
        code="car",
        name="Car",
        price_paise=750000,
        included_lessons=20,
        lesson_minutes=45,
        vehicle_type="car",
    )
    Enrolment.objects.create(person=person, course=course, price_paise=750000, included_lessons=20)
    return person


def licence(person, *, issued_on=None, expires_on=None, kind="learners"):
    return Licence.objects.create(
        person=person,
        kind=kind,
        number="DEMO",
        issued_on=issued_on or TODAY - timedelta(days=29),
        expires_on=expires_on or TODAY + timedelta(days=31),
    )


def items(client):
    response = client.get("/api/attention")
    assert response.status_code == 200
    return response.json()


def keys(client):
    return {item["key"] for item in items(client)}


def test_office_only(api, client, log_in, priya, suresh):
    assert api.get("/api/attention").json()["code"] == "NOT_LOGGED_IN"
    for user in (priya, suresh):
        response = log_in(user).get("/api/attention")
        assert response.status_code == 403
        assert response.json()["code"] == "NOT_ALLOWED"
    assert items(client) == []


def test_expiry_31_and_30_days_and_cause_fixed(client, learner, clock, mailoutbox):
    record = licence(learner)
    assert items(client) == []
    clock.advance(days=1)
    result = items(client)
    assert len(result) == 2  # day 30 after issue is also reached
    expiry = next(item for item in result if item["kind"] == "licence-expiry")
    context = expiry.pop("context")
    assert (context["subject_id"], context["task"]) == (str(learner.id), "renewal")
    assert expiry == {
        "key": f"licence-expiry:{learner.id}",
        "kind": "licence-expiry",
        "urgency": "soon",
        "title": "Kiran's learner's licence is running out",
        "detail": "Expires on 2027-02-11.",
        "due_at": "2027-02-11T23:59:59.999999+05:30",
        "action": {"label": "Review learner", "target": "/office/learners"},
    }
    record.expires_on += timedelta(days=50)
    record.save(update_fields=["expires_on"])
    assert expiry["key"] not in keys(client)
    assert mailoutbox == []


def test_driving_test_opens_day_30_not_day_29_and_booking_removes_it(client, learner, clock):
    licence(learner, expires_on=TODAY + timedelta(days=90))
    assert items(client) == []
    clock.advance(days=1)
    key = f"driving-test-open:{learner.id}"
    assert key in keys(client)
    test = RTOTest.objects.create(
        person=learner, kind="driving", test_on=TODAY + timedelta(days=50), result="pending"
    )
    assert key not in keys(client)
    test.result = "failed"
    test.save(update_fields=["result"])
    assert key in keys(client)
    test.result = "passed"
    test.save(update_fields=["result"])
    assert items(client) == []


def test_latest_licence_full_licence_and_enrolment_scope(client, learner):
    licence(learner, issued_on=TODAY - timedelta(days=80), expires_on=TODAY + timedelta(days=1))
    licence(learner, issued_on=TODAY - timedelta(days=10), expires_on=TODAY + timedelta(days=100))
    enquiry = Person.objects.create(name="Enquiry", phone="+910000000002")
    licence(enquiry, expires_on=TODAY + timedelta(days=1))
    assert items(client) == []
    latest = Licence.objects.get(person=learner, issued_on=TODAY - timedelta(days=10))
    latest.expires_on = TODAY + timedelta(days=3)
    latest.save(update_fields=["expires_on"])
    assert keys(client) == {f"licence-expiry:{learner.pk}"}
    licence(learner, kind="full", issued_on=TODAY, expires_on=TODAY + timedelta(days=365))
    assert items(client) == []


def test_urgency_order_and_stable_keys(client, learner, clock):
    record = licence(
        learner, issued_on=TODAY - timedelta(days=50), expires_on=TODAY + timedelta(days=1)
    )
    initial = items(client)
    assert len(initial) == 2
    assert all(entry["urgency"] == "soon" for entry in initial)
    assert [entry["key"] for entry in initial] == sorted(entry["key"] for entry in initial)
    clock.advance(days=1)
    later = items(client)
    assert {entry["key"] for entry in initial} == {entry["key"] for entry in later}
    assert all(entry["urgency"] == "now" for entry in later)
    assert record.expires_on == TODAY + timedelta(days=1)


def test_expired_licence_does_not_claim_test_can_be_booked(client, learner):
    licence(learner, issued_on=TODAY - timedelta(days=50), expires_on=TODAY - timedelta(days=1))
    result = items(client)
    assert len(result) == 2
    assert all(entry["urgency"] == "now" for entry in result)
    test_item = next(entry for entry in result if entry["kind"] == "driving-test-open")
    assert "valid learner's licence" in test_item["title"]
    assert test_item["action"]["label"] == "Review learner"


def test_an_additional_rule_can_be_registered_without_changing_existing_rules(client):
    @attention_rule
    def another_rule():
        return [
            AttentionItem(
                key="example:1",
                kind="example",
                urgency="now",
                title="New rule",
                detail="Details",
                due_at=datetime(2027, 1, 11, tzinfo=IST),
                action={"label": "Review", "target": "/office"},
            )
        ]

    try:
        assert [item["key"] for item in items(client)] == ["example:1"]
    finally:
        _rules.remove(another_rule)
