"""Office instructor changes through HTTP, checked against real scheduling and PostgreSQL."""

from datetime import time

import pytest

from instructors.models import Instructor, Leave, Shift
from learners.models import Person
from scheduling.models import LessonStatus

from .test_slots import TUESDAY, add_instructor, add_lesson, add_vehicle, at, enrol, starts


@pytest.fixture
def setup_school(db, office, priya, log_in):
    client = log_in(office)
    car = add_vehicle()
    instructor = add_instructor(hours=("10:00", "11:00"))
    enrol(priya.person)

    def slots():
        response = client.get("/api/slots", {
            "learner_id": priya.person_id, "from": TUESDAY, "to": TUESDAY
        })
        assert response.status_code == 200, response.json()
        return [
            option for option in response.json()["options"]
            if option["instructor"]["id"] == str(instructor.pk)
        ]

    assert starts(slots()) == [at("10:00"), at("10:15")]
    return client, instructor, car, slots


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"shifts": [{"weekday": 1, "start_time": "11:00", "end_time": "11:45"}]}, ["11:00"]),
        ({"shifts": [{
            "weekday": 1, "start_time": "10:00", "end_time": "11:00",
            "break_start": "10:00", "break_end": "10:15"
        }]}, ["10:15"]),
        ({"vehicle_types": ["scooter"]}, []),
    ],
)
def test_each_profile_edit_changes_slots(setup_school, change, expected, mailoutbox):
    client, instructor, _, slots = setup_school
    response = client.put(f"/api/instructors/{instructor.pk}", change)
    assert response.status_code == 200, response.json()
    assert response.json()["affected_lessons"] == []
    assert [start.time() for start in starts(slots())] == [
        time.fromisoformat(value) for value in expected
    ]
    assert mailoutbox == []


def test_leave_changes_slots(setup_school, mailoutbox):
    client, instructor, _, slots = setup_school
    response = client.post(f"/api/instructors/{instructor.pk}/leave", {
        "starts_at": at("10:00").isoformat(), "ends_at": at("10:15").isoformat(),
        "reason": "Appointment"
    })
    assert response.status_code == 201, response.json()
    assert starts(slots()) == [at("10:15")]
    assert response.json()["leave"][0]["reason"] == "Appointment"
    assert mailoutbox == []


def test_correcting_leave_changes_slots_and_preserves_existing_lessons(setup_school):
    client, instructor, car, slots = setup_school
    created = client.post(f"/api/instructors/{instructor.pk}/leave", {
        "starts_at": at("10:00").isoformat(), "ends_at": at("10:15").isoformat(),
    })
    assert starts(slots()) == [at("10:15")]
    absence_id = created.json()["leave"][0]["id"]
    corrected = client.put(f"/api/instructors/{instructor.pk}/leave/{absence_id}", {
        "starts_at": at("10:45").isoformat(), "ends_at": at("11:00").isoformat(),
        "reason": "Corrected",
    })
    assert corrected.status_code == 200, corrected.json()
    assert starts(slots()) == [at("10:00")]
    other = Person.objects.create(name="Other", phone="+919800009999")
    lesson = add_lesson(other, instructor, car, at("10:00"))
    updated = client.put(f"/api/instructors/{instructor.pk}/leave/{absence_id}", {
        "starts_at": at("10:00").isoformat(), "ends_at": at("10:15").isoformat(),
        "reason": "Revised",
    })
    assert updated.status_code == 200, updated.json()
    assert updated.json()["affected_lessons"][0]["id"] == str(lesson.pk)
    assert updated.json()["leave"][0]["reason"] == "Revised"
    lesson.refresh_from_db()
    assert lesson.status == LessonStatus.CONFIRMED


@pytest.mark.parametrize("kind", ["shifts", "breaks", "vehicle_types", "leave"])
def test_clashing_edit_warns_with_confirmed_lesson_and_keeps_it(setup_school, kind, mailoutbox):
    client, instructor, car, _ = setup_school
    other = Person.objects.create(name="Other", phone="+919800009999")
    lesson = add_lesson(other, instructor, car, at("10:00"))
    if kind == "shifts":
        response = client.put(f"/api/instructors/{instructor.pk}", {
            "shifts": [{"weekday": 1, "start_time": "11:00", "end_time": "12:00"}]
        })
    elif kind == "breaks":
        response = client.put(f"/api/instructors/{instructor.pk}", {
            "shifts": [{
                "weekday": 1, "start_time": "10:00", "end_time": "11:00",
                "break_start": "10:00", "break_end": "10:45"
            }]
        })
    elif kind == "vehicle_types":
        response = client.put(f"/api/instructors/{instructor.pk}", {
            "vehicle_types": ["scooter"]
        })
    else:
        response = client.post(f"/api/instructors/{instructor.pk}/leave", {
            "starts_at": at("10:15").isoformat(), "ends_at": at("10:45").isoformat()
        })
    assert response.status_code in (200, 201), response.json()
    assert response.json()["affected_lessons"] == [{
        "id": str(lesson.pk), "learner": {"id": str(other.pk), "name": "Other"},
        "starts_at": at("10:00").isoformat(), "ends_at": at("10:45").isoformat()
    }]
    lesson.refresh_from_db()
    assert lesson.status == LessonStatus.CONFIRMED
    assert lesson.starts_at == at("10:00")
    assert mailoutbox == []


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"shifts": [{"weekday": 1, "start_time": "11:00", "end_time": "10:00"}]},
         "shifts.0.end_time"),
        ({"shifts": [{
            "weekday": 1, "start_time": "10:00", "end_time": "11:00",
            "break_start": "10:30"
        }]}, "shifts.0.break_end"),
        ({"shifts": [{
            "weekday": 1, "start_time": "10:00", "end_time": "11:00",
            "break_start": "10:30", "break_end": "11:30"
        }]}, "shifts.0.break_end"),
        ({"shifts": [
            {"weekday": 1, "start_time": "10:00", "end_time": "11:00"},
            {"weekday": 1, "start_time": "10:30", "end_time": "11:30"},
        ]}, "shifts.1.start_time"),
    ],
)
def test_invalid_shift_times_name_field_and_do_not_edit(setup_school, payload, field):
    client, instructor, _, slots = setup_school
    response = client.put(f"/api/instructors/{instructor.pk}", payload)
    assert response.status_code == 422
    assert response.json()["field"] == field
    assert starts(slots()) == [at("10:00"), at("10:15")]


@pytest.mark.parametrize(
    ("start", "end", "field"),
    [
        ("2027-01-12T11:00:00+05:30", "2027-01-12T10:00:00+05:30", "ends_at"),
        ("2027-01-12T10:00:00", "2027-01-12T11:00:00+05:30", "starts_at"),
        ("2027-01-12T10:00:00+05:30", "nonsense", "ends_at"),
    ],
)
def test_invalid_leave_times_name_field_and_do_not_add(setup_school, start, end, field):
    client, instructor, _, slots = setup_school
    response = client.post(f"/api/instructors/{instructor.pk}/leave", {
        "starts_at": start, "ends_at": end
    })
    assert response.status_code == 422
    assert response.json()["field"] == field
    assert not Leave.objects.filter(instructor=instructor).exists()
    assert starts(slots()) == [at("10:00"), at("10:15")]


def test_list_detail_and_new_instructor_follow_fake_clock(setup_school, clock, mailoutbox):
    client, instructor, _, _ = setup_school
    lesson = add_lesson(Person.objects.create(name="Guest", phone="+919800008888"),
                        instructor, add_vehicle(name="Car 2"), at("10:00"))
    clock.set(at("10:10"))
    listing = client.get("/api/instructors")
    assert listing.status_code == 200
    item = listing.json()[0]
    assert item["on_shift_now"] is True
    assert [row["id"] for row in item["todays_lessons"]] == [str(lesson.pk)]
    assert client.get(f"/api/instructors/{instructor.pk}").json()["id"] == item["id"]
    clock.set(at("11:10"))
    assert client.get("/api/instructors").json()[0]["on_shift_now"] is False
    created = client.post("/api/instructors", {
        "name": "New teacher", "vehicle_types": ["car"],
        "shifts": [{"weekday": 1, "start_time": "12:00", "end_time": "14:00"}]
    })
    assert created.status_code == 201, created.json()
    assert Instructor.objects.filter(name="New teacher").exists()
    assert Shift.objects.filter(instructor__name="New teacher", weekday=1).exists()
    assert mailoutbox == []


def test_only_office_can_change_or_read_instructors(api, priya, suresh, log_in, setup_school):
    _, instructor, _, _ = setup_school
    for client, status in [(api, 401), (log_in(priya), 403), (log_in(suresh), 403)]:
        for method, url, data in (
            ("get", "/api/instructors", None),
            ("get", f"/api/instructors/{instructor.pk}", None),
            ("post", "/api/instructors", {"name": "Nobody"}),
            ("put", f"/api/instructors/{instructor.pk}", {"name": "Nobody"}),
            ("post", f"/api/instructors/{instructor.pk}/leave", {}),
            ("put", f"/api/instructors/{instructor.pk}/leave/1", {}),
        ):
            response = getattr(client, method)(url, data) if data is not None else client.get(url)
            assert response.status_code == status
    instructor.refresh_from_db()
    assert instructor.name == "Deepa"
