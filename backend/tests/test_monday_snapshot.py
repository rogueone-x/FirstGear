from datetime import date, datetime, time, timedelta
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APIClient

from accounts.models import User
from common import clock as app_clock
from courses.models import Enrolment
from fleet.models import Breakdown, Vehicle, VehicleDueDate
from instructors.models import Instructor, Leave, Shift
from learners.models import Person
from licensing.models import Licence, RTOTest
from scheduling.models import Lesson, LessonKind, LessonStatus

from .conftest import IST

MONDAY = datetime(2027, 1, 11, 6, 15, tzinfo=IST)
DEMO_PATHS = ("/api/demo/clock", "/api/demo/load", "/api/demo/login-as")


@pytest.fixture
def mode():
    def set_mode(enabled):
        # Load the real URL configuration afresh, as at Django startup.
        urls_path = Path(__file__).resolve().parents[1] / "config" / "urls.py"
        spec = spec_from_file_location("test_demo_urlconf", urls_path)
        urls = module_from_spec(spec)
        with override_settings(DEMO_MODE=enabled, ROOT_URLCONF=urls):
            spec.loader.exec_module(urls)
            yield

    return set_mode


@pytest.fixture
def demo_mode(mode):
    yield from mode(True)


@pytest.fixture
def no_demo_mode(mode):
    yield from mode(False)


def client_for(token):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


@pytest.fixture
def demo_office(api, demo_mode, transactional_db):
    call_command("create_demo_logins")
    login = api.post("/api/login", {"email": "office@example.com", "password": "firstgear-demo"})
    assert login.status_code == 200
    return client_for(login.json()["token"])


def load_snapshot(client):
    response = client.post("/api/demo/load", {"snapshot": "monday"})
    assert response.status_code == 200, response.json()
    assert response.json()["snapshot"] == "monday"
    assert datetime.fromisoformat(response.json()["now"]) == MONDAY
    assert response.json()["role"] == "office"
    return client_for(response.json()["token"])


def test_snapshot_replaces_demo_data_twice_and_resets_clock(demo_office, mailoutbox):
    new_office = load_snapshot(demo_office)
    old_priya = Person.objects.get(name="Priya").pk
    first_counts = (Person.objects.count(), Lesson.objects.count(), Enrolment.objects.count())
    Person.objects.create(name="Temporary", phone="+910000000999")
    assert (
        new_office.post("/api/demo/clock", {"now": "2027-01-12T09:00:00+05:30"}).status_code == 200
    )
    assert app_clock.now() == datetime(2027, 1, 12, 9, tzinfo=IST)

    latest_office = load_snapshot(new_office)
    assert app_clock.now() == MONDAY
    assert not Person.objects.filter(name="Temporary").exists()
    assert not Person.objects.filter(pk=old_priya).exists()
    assert first_counts == (
        Person.objects.count(),
        Lesson.objects.count(),
        Enrolment.objects.count(),
    )
    assert latest_office.get("/api/me").json()["role"] == "office"
    assert demo_office.get("/api/me").status_code == 401
    assert new_office.get("/api/me").status_code == 401
    assert mailoutbox == []


def test_car_7_monday_seed(demo_office):
    load_snapshot(demo_office)
    assert Vehicle.objects.filter(type="car").count() == 12
    assert Vehicle.objects.filter(type="scooter").count() == 6
    assert Instructor.objects.count() == 10
    assert list(
        Leave.objects.filter(starts_at__lte=MONDAY, ends_at__gt=MONDAY).values_list(
            "instructor__name", flat=True
        )
    ) == ["Vikram"]
    for start, end, names in (
        (6, 14, {"Suresh", "Anil", "Deepa", "Farhan", "Ganesh"}),
        (12, 20, {"Meera", "Sunil", "Lakshmi", "Pooja"}),
    ):
        assert names <= set(
            Shift.objects.filter(weekday=0, start_time=time(start), end_time=time(end)).values_list(
                "instructor__name", flat=True
            )
        )
    assert set(
        Breakdown.objects.filter(returned_at=None).values_list("vehicle__name", flat=True)
    ) == {"Car 11"}
    assert Vehicle.objects.get(name="Car 3").model == Vehicle.objects.get(name="Car 7").model
    monday_lessons = Lesson.objects.filter(
        starts_at__gte=MONDAY.replace(hour=0, minute=0),
        starts_at__lt=MONDAY.replace(hour=0, minute=0) + timedelta(days=1),
    )
    assert not monday_lessons.filter(
        vehicle__name__in=["Car 3", "Car 9", "Car 10", "Car 12"]
    ).exists()
    car_7 = list(monday_lessons.filter(vehicle__name="Car 7").order_by("starts_at"))
    assert [
        (lesson.starts_at.astimezone(IST).time(), lesson.person.name, lesson.instructor.name)
        for lesson in car_7
    ] == [
        (time(6, 15), "Rohan", "Suresh"),
        (time(7, 15), "Priya", "Suresh"),
        (time(8, 30), "Neha", "Suresh"),
        (time(11), "Arjun", "Suresh"),
        (time(17), "Kavya", "Meera"),
    ]
    assert car_7[0].busy.lower == MONDAY - timedelta(minutes=15)
    assert car_7[3].kind == LessonKind.TEST
    assert car_7[3].rto_test.test_on == MONDAY.date()
    assert car_7[4].person.woman_instructor_must and car_7[4].instructor.is_woman
    assert car_7[2].enrolment.next_lesson_number == 4


def test_kiran_attention_after_loading_monday(demo_office):
    client = load_snapshot(demo_office)
    response = client.get("/api/attention")
    assert response.status_code == 200
    assert any(
        item["kind"] == "licence-expiry" and "Kiran" in item["title"] for item in response.json()
    )


def test_monday_bills_and_harsh_payment_attention(demo_office):
    client = load_snapshot(demo_office)
    priya = Enrolment.objects.get(person__name="Priya")
    bill = client.get(f"/api/learners/{priya.person_id}/bill").json()
    assert bill["paid_paise"] == bill["balance_paise"] == priya.price_paise // 2
    attention = client.get("/api/attention").json()
    unpaid = [item for item in attention if item["kind"] == "unpaid-balance"]
    assert [item["title"] for item in unpaid] == ["Harsh has ₹3,750.00 unpaid"]


def test_scooter_4_insurance_attention_after_loading_monday(demo_office, mailoutbox):
    client = load_snapshot(demo_office)
    response = client.get("/api/attention")
    assert response.status_code == 200
    scooter = Vehicle.objects.get(name="Scooter 4")
    item = next(
        item for item in response.json() if item["key"] == f"vehicle-insurance:{scooter.pk}"
    )
    assert "Scooter 4" in item["title"]
    assert item["due_at"] == "2027-01-17T23:59:59.999999+05:30"
    assert item["urgency"] == "soon"
    assert mailoutbox == []


def test_sneha_enquiry_attention_after_loading_monday(demo_office):
    client = load_snapshot(demo_office)
    response = client.get("/api/attention")
    assert response.status_code == 200
    assert any(
        item["kind"] == "enquiry-follow-up" and "Sneha" in item["title"] for item in response.json()
    )


def test_priya_progress_is_derived_from_lessons(demo_office):
    client = load_snapshot(demo_office)
    enrolment = Enrolment.objects.get(person__name="Priya")
    token = client.post("/api/demo/login-as", {"email": "learner@example.com"}).json()["token"]
    progress = client_for(token).get(f"/api/learners/{enrolment.person_id}/progress").json()
    assert [(s["name"], s["rating"]) for s in progress["skills"]] == [
        ("Hill start", "needs_work"),
        ("Reverse parking", "needs_work"),
        ("Steering", "confident"),
    ]
    assert progress["notes"][0]["instructor"] == "Suresh"
    assert enrolment.included_lessons == 20
    assert enrolment.lessons_left == 9
    assert enrolment.next_lesson_number == 12
    assert enrolment.lessons.filter(status=LessonStatus.COMPLETED, uses_lesson=True).count() == 11
    assert (
        enrolment.lessons.filter(status=LessonStatus.CONFIRMED).update(
            status=LessonStatus.COMPLETED, uses_lesson=True
        )
        == 1
    )
    assert enrolment.next_lesson_number == 13
    assert Licence.objects.get(person=enrolment.person).issued_on == date(2026, 12, 18)
    assert RTOTest.objects.get(person=enrolment.person).test_on == date(2027, 1, 22)
    assert VehicleDueDate.objects.get(vehicle__name="Scooter 4", kind="insurance").due_on == date(
        2027, 1, 17
    )


def test_office_can_log_in_as_seeded_people(demo_office, mailoutbox):
    client = load_snapshot(demo_office)
    for email, role, link, name in (
        ("learner@example.com", "learner", "learner", "Priya"),
        ("instructor@example.com", "instructor", "instructor", "Suresh"),
        ("meera@example.invalid", "instructor", "instructor", "Meera"),
    ):
        login = client.post("/api/demo/login-as", {"email": email})
        assert login.status_code == 200
        assert login.json()["role"] == role
        assert client_for(login.json()["token"]).get("/api/me").json()[link]["name"] == name
    outsider = User.objects.create_user("other@example.invalid", "other-password", "office")
    assert client.post("/api/demo/login-as", {"email": outsider.email}).status_code == 404
    assert client.get("/api/me").json()["role"] == "office"
    assert mailoutbox == []


def test_seed_contact_data_cannot_identify_real_recipients(demo_office):
    load_snapshot(demo_office)
    assert all(
        email.endswith("@example.invalid")
        for email in Person.objects.values_list("email", flat=True)
    )
    assert all(
        email.split("@")[1] in {"example.invalid", "example.com"}
        for email in User.objects.values_list("email", flat=True)
    )
    phones = list(Person.objects.values_list("phone", flat=True))
    phones += list(Instructor.objects.values_list("phone", flat=True))
    assert all(len(phone) == 13 and phone.startswith("+910") for phone in phones)


def test_demo_controls_require_office(api, demo_mode, log_in, priya):
    learner = log_in(priya)
    for path in DEMO_PATHS:
        assert api.post(path, {}).json()["code"] == "NOT_LOGGED_IN"
        assert learner.post(path, {}).json()["code"] == "NOT_ALLOWED"


def test_demo_controls_are_absent_when_disabled(api, no_demo_mode):
    for path in DEMO_PATHS:
        response = api.post(path, {})
        assert response.status_code == 404
        assert response.json()["code"] == "NOT_FOUND"


def test_demo_controls_reject_invalid_inputs(demo_office):
    response = demo_office.post("/api/demo/clock", {"now": "2027-01-12T09:00:00"})
    assert response.status_code == 422
    assert response.json()["field"] == "now"
    response = demo_office.post("/api/demo/load", {"snapshot": "unknown"})
    assert response.status_code == 422
    assert response.json()["field"] == "snapshot"
    assert demo_office.get("/api/me").status_code == 200
