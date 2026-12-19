from datetime import datetime, time, timedelta

import pytest

from fleet.models import Breakdown, Vehicle
from instructors.models import Instructor, Leave, Shift
from scheduling.models import Lesson

from .conftest import IST
from .test_monday_snapshot import demo_mode, demo_office, load_snapshot, mode  # noqa: F401


@pytest.fixture
def snapshot_office(demo_office):  # noqa: F811
    return demo_office


def at(hour, minute=0, day=11):
    return datetime(2027, 1, day, hour, minute, tzinfo=IST)


def by_name(items, name):
    return next(item for item in items if item["name"] == name)


def test_monday_board_from_http_has_every_resource_and_correct_lessons(snapshot_office, mailoutbox):
    office = load_snapshot(snapshot_office)
    response = office.get("/api/day?date=2027-01-11")
    assert response.status_code == 200, response.json()
    board = response.json()
    assert board["date"] == "2027-01-11"
    assert datetime.fromisoformat(board["now"]) == at(6, 15)
    assert len(board["vehicles"]) == 18
    assert len(board["instructors"]) == 10
    assert [item["name"] for item in board["vehicles"][:12]] == [
        f"Car {number}" for number in range(1, 13)
    ]
    car_7 = by_name(board["vehicles"], "Car 7")
    lessons = sorted(
        (lesson for lesson in board["lessons"] if lesson["vehicle"]["id"] == car_7["id"]),
        key=lambda lesson: lesson["starts_at"],
    )
    assert [
        (
            datetime.fromisoformat(lesson["starts_at"]).astimezone(IST).time(),
            datetime.fromisoformat(lesson["ends_at"])
            - datetime.fromisoformat(lesson["starts_at"]),
            lesson["learner"]["name"],
            lesson["instructor"]["name"],
        )
        for lesson in lessons
    ] == [
        (time(6, 15), timedelta(minutes=45), "Rohan", "Suresh"),
        (time(7, 15), timedelta(minutes=45), "Priya", "Suresh"),
        (time(8, 30), timedelta(minutes=45), "Neha", "Suresh"),
        (time(11), timedelta(minutes=60), "Arjun", "Suresh"),
        (time(17), timedelta(minutes=45), "Kavya", "Meera"),
    ]
    assert datetime.fromisoformat(lessons[0]["pickup_starts_at"]) == at(6)
    assert lessons[0]["pickup_address"] == "Demo Junction gate"
    assert lessons[1]["pickup_starts_at"] is None
    assert lessons[3]["kind"] == "test"
    assert by_name(board["vehicles"], "Car 11")["out_of_service"] is True
    assert by_name(board["vehicles"], "Car 11")["outages"] == [
        {"starts_at": at(0).isoformat(), "ends_at": at(0, day=12).isoformat()}
    ]
    assert not car_7["out_of_service"]
    assert by_name(board["instructors"], "Vikram")["leave"] == [
        {"starts_at": at(0).isoformat(), "ends_at": at(0, day=12).isoformat()}
    ]
    assert by_name(board["instructors"], "Suresh")["shifts"][0]["starts_at"] == at(
        6
    ).isoformat()
    assert mailoutbox == []


def test_other_date_breaks_partial_leave_and_outage_are_clipped(snapshot_office, mailoutbox):
    office = load_snapshot(snapshot_office)
    suresh = Instructor.objects.get(name="Suresh")
    shift = Shift.objects.get(instructor=suresh, weekday=1)
    shift.break_start, shift.break_end = time(9), time(9, 30)
    shift.save()
    Leave.objects.create(instructor=suresh, starts_at=at(12, day=12), ends_at=at(14, day=12))
    car = Vehicle.objects.get(name="Car 7")
    Breakdown.objects.create(
        vehicle=car, reported_by_id=office.get("/api/me").json()["id"],
        reported_at=at(10, day=12), returned_at=at(11, day=12),
    )

    response = office.get("/api/day?date=2027-01-12")
    assert response.status_code == 200
    board = response.json()
    assert board["lessons"] == []
    assert by_name(board["instructors"], "Vikram")["leave"] == []
    person = by_name(board["instructors"], "Suresh")
    assert person["shifts"][0]["breaks"] == [
        {"starts_at": at(9, day=12).isoformat(), "ends_at": at(9, 30, 12).isoformat()}
    ]
    assert person["leave"] == [
        {"starts_at": at(12, day=12).isoformat(), "ends_at": at(14, day=12).isoformat()}
    ]
    assert by_name(board["vehicles"], "Car 7")["outages"] == [
        {"starts_at": at(10, day=12).isoformat(), "ends_at": at(11, day=12).isoformat()}
    ]
    assert mailoutbox == []


def test_date_defaults_to_fake_clock_and_invalid_date_is_named(snapshot_office, clock):
    office = load_snapshot(snapshot_office)
    # Loading the snapshot sets its own clock; the shared clock is still replaceable.
    from common import clock as app_clock

    app_clock.replace(clock)
    clock.set(at(8, day=12))
    board = office.get("/api/day").json()
    assert board["date"] == "2027-01-12"
    assert datetime.fromisoformat(board["now"]) == at(8, day=12)
    invalid = office.get("/api/day?date=tomorrow")
    assert invalid.status_code == 422
    assert invalid.json()["field"] == "date"


def test_only_office_can_read_day(api, priya, suresh, log_in):
    assert api.get("/api/day").json()["code"] == "NOT_LOGGED_IN"
    for user in (priya, suresh):
        response = log_in(user).get("/api/day")
        assert response.status_code == 403
        assert response.json()["code"] == "NOT_ALLOWED"


def test_cancellation_is_not_on_board(snapshot_office):
    office = load_snapshot(snapshot_office)
    Lesson.objects.filter(person__name="Rohan", starts_at=at(6, 15)).update(
        status="cancelled_by_school"
    )
    board = office.get("/api/day?date=2027-01-11").json()
    assert not any(lesson["learner"]["name"] == "Rohan" for lesson in board["lessons"])
