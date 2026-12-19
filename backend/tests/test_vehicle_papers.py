from datetime import date, datetime, time, timedelta

import pytest

from courses.models import Course, Enrolment
from fleet.models import Vehicle, VehicleDueDate
from instructors.models import Instructor, Shift
from licensing.models import Licence
from scheduling.models import Lesson

from .conftest import IST

pytestmark = pytest.mark.django_db
TODAY = date(2027, 1, 11)
KINDS = ("insurance", "rc", "puc", "permit", "service")


@pytest.fixture
def client(log_in, office):
    return log_in(office)


@pytest.fixture
def car(db):
    vehicle = Vehicle.objects.create(name="Car 1", type="car", model="Demo", registration="DEMO-1")
    for kind in KINDS:
        VehicleDueDate.objects.create(vehicle=vehicle, kind=kind, due_on=TODAY + timedelta(days=60))
    return vehicle


def attention(client):
    response = client.get("/api/attention")
    assert response.status_code == 200
    return response.json()


def vehicle(client, car):
    response = client.get(f"/api/vehicles/{car.pk}")
    assert response.status_code == 200
    return response.json()


def renew(client, car, **dates):
    response = client.put(f"/api/vehicles/{car.pk}", {"due_dates": dates})
    assert response.status_code == 200, response.json()
    return response.json()


def slot_setup(car, priya):
    course = Course.objects.create(
        code="car", name="Car", price_paise=1, included_lessons=20,
        lesson_minutes=45, vehicle_type="car",
    )
    Enrolment.objects.create(person=priya.person, course=course, price_paise=1, included_lessons=20)
    Licence.objects.create(
        person=priya.person, kind="learners", issued_on=TODAY - timedelta(days=20),
        expires_on=TODAY + timedelta(days=90),
    )
    instructor = Instructor.objects.create(name="Deepa", vehicle_types=["car"])
    for weekday in range(7):
        Shift.objects.create(
            instructor=instructor, weekday=weekday, start_time=time(10), end_time=time(10, 45)
        )
    return instructor


def slots(client, priya, day):
    response = client.get("/api/slots", {
        "learner_id": priya.person_id, "from": day.isoformat(), "to": day.isoformat(),
    })
    assert response.status_code == 200, response.json()
    return response.json()["options"]


def test_office_vehicle_list_and_detail_show_all_dates_and_who_used_it_when(
    client, car, priya, rohan, mailoutbox,
):
    instructor = Instructor.objects.create(name="Deepa", vehicle_types=["car"])
    lesson = Lesson.objects.create(
        person=priya.person, instructor=instructor, vehicle=car,
        starts_at=datetime(2027, 1, 12, 10, tzinfo=IST),
        ends_at=datetime(2027, 1, 12, 10, 45, tzinfo=IST),
        status="confirmed", kind="course",
    )
    Lesson.objects.create(
        person=rohan.person, instructor=instructor, vehicle=car,
        starts_at=datetime(2027, 1, 13, 10, tzinfo=IST),
        ends_at=datetime(2027, 1, 13, 10, 45, tzinfo=IST),
        status="cancelled_by_school", kind="course",
    )
    response = client.get("/api/vehicles")
    assert response.status_code == 200
    assert response.json() == [vehicle(client, car)]
    row = response.json()[0]
    assert set(row["due_dates"]) == set(KINDS)
    assert row["lessons"] == [{
        "id": str(lesson.pk),
        "learner": {"id": str(priya.person_id), "name": "Priya"},
        "instructor": {"id": str(instructor.pk), "name": "Deepa"},
        "starts_at": "2027-01-12T10:00:00+05:30",
        "ends_at": "2027-01-12T10:45:00+05:30",
    }]
    assert row["next_due"] == "2027-03-12"
    assert not row["out_of_service"]
    assert mailoutbox == []


def test_only_office_can_read_or_renew_and_invalid_edits_are_refused(
    api, client, car, log_in, priya,
):
    for method, path, body in (
        ("get", "/api/vehicles", None),
        ("get", f"/api/vehicles/{car.pk}", None),
        ("put", f"/api/vehicles/{car.pk}", {"due_dates": {"insurance": "2028-01-01"}}),
    ):
        assert getattr(api, method)(path, body).json()["code"] == "NOT_LOGGED_IN"
        assert getattr(log_in(priya), method)(path, body).json()["code"] == "NOT_ALLOWED"
    assert client.get("/api/vehicles/999999").status_code == 404
    invalid = client.put(f"/api/vehicles/{car.pk}", {"due_dates": {"rc": None}})
    assert invalid.status_code == 422
    assert invalid.json()["field"] == "due_dates.rc"


@pytest.mark.parametrize("kind", KINDS)
def test_14_day_notice_renewal_and_overdue_service(client, car, kind, clock, mailoutbox):
    record = car.due_dates.get(kind=kind)
    record.due_on = TODAY + timedelta(days=15)
    record.save(update_fields=["due_on"])
    assert not any(item["kind"] == f"vehicle-{kind}" for item in attention(client))
    clock.advance(days=1)
    item = next(item for item in attention(client) if item["kind"] == f"vehicle-{kind}")
    assert item["key"] == f"vehicle-{kind}:{car.pk}"
    assert item["urgency"] == "soon"
    assert item["due_at"] == "2027-01-26T23:59:59.999999+05:30"
    assert item["action"]["target"] == f"/office/vehicles/{car.pk}"
    clock.advance(days=15)
    item = next(item for item in attention(client) if item["kind"] == f"vehicle-{kind}")
    assert item["urgency"] == "now"
    assert "overdue" in item["title"]
    renew(client, car, **{kind: "2027-12-31"})
    assert not any(item["kind"] == f"vehicle-{kind}" for item in attention(client))
    assert vehicle(client, car)["due_dates"][kind] == "2027-12-31"
    assert mailoutbox == []


@pytest.mark.parametrize("kind", KINDS[:4])
def test_expired_paper_blocks_slots_and_names_affected_lessons(
    client, car, priya, rohan, kind, clock, mailoutbox,
):
    instructor = slot_setup(car, priya)
    due = TODAY + timedelta(days=1)
    record = car.due_dates.get(kind=kind)
    record.due_on = due
    record.save(update_fields=["due_on"])
    day_after = due + timedelta(days=1)
    assert len(slots(client, priya, due)) == 1
    assert slots(client, priya, day_after) == []
    lesson = Lesson.objects.create(
        person=rohan.person, instructor=instructor, vehicle=car,
        starts_at=datetime.combine(day_after, time(10), IST),
        ends_at=datetime.combine(day_after, time(10, 45), IST),
        status="confirmed", kind="course",
    )
    item = next(item for item in attention(client) if item["kind"] == f"vehicle-{kind}")
    assert "Rohan" in item["detail"]
    assert f"lesson {lesson.pk}" in item["detail"]
    assert "13 Jan 2027" in item["detail"]
    clock.advance(days=2)
    expired = next(item for item in attention(client) if item["kind"] == f"vehicle-{kind}")
    assert expired["urgency"] == "now"
    assert f"lesson {lesson.pk}" in expired["detail"]
    assert slots(client, priya, day_after) == []
    renew(client, car, **{kind: "2027-12-31"})
    assert len(slots(client, priya, day_after)) == 0  # Rohan still holds that slot
    lesson.status = "cancelled_by_school"
    lesson.save(update_fields=["status"])
    assert len(slots(client, priya, day_after)) == 1
    assert mailoutbox == []


def test_late_service_does_not_block_slots(client, car, priya):
    slot_setup(car, priya)
    record = car.due_dates.get(kind="service")
    record.due_on = TODAY - timedelta(days=1)
    record.save(update_fields=["due_on"])
    item = next(item for item in attention(client) if item["kind"] == "vehicle-service")
    assert item["urgency"] == "now"
    assert len(slots(client, priya, TODAY + timedelta(days=1))) == 1


def test_missing_paper_raises_item_and_blocks_slots(client, car, priya):
    slot_setup(car, priya)
    car.due_dates.filter(kind="puc").delete()
    item = next(item for item in attention(client) if item["kind"] == "vehicle-puc")
    assert item["urgency"] == "now"
    assert "missing" in item["title"]
    assert slots(client, priya, TODAY + timedelta(days=1)) == []
    renew(client, car, puc="2027-12-31")
    assert len(slots(client, priya, TODAY + timedelta(days=1))) == 1
    assert not any(item["kind"] == "vehicle-puc" for item in attention(client))


def test_renewing_selected_dates_preserves_others_and_latest_record_counts(client, car):
    before = vehicle(client, car)["due_dates"]
    updated = renew(client, car, insurance="2028-01-17", permit="2028-02-01")
    assert updated["due_dates"] == {
        **before, "insurance": "2028-01-17", "permit": "2028-02-01",
    }
    assert car.due_dates.filter(kind="insurance").count() == 2
    renew(client, car, insurance="2028-01-17")
    assert car.due_dates.filter(kind="insurance").count() == 2


