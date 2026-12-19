from datetime import timedelta

import pytest

from .test_booking import free_times, selection
from .test_slots import TUESDAY, add_instructor, add_lesson, add_vehicle, at, enrol, starts


def choice(option):
    return {
        "instructor_id": option["instructor"]["id"],
        "vehicle_id": option["vehicle"]["id"],
        "starts_at": option["starts_at"],
    }


@pytest.fixture
def booked_lesson(priya, log_in):
    add_lesson(
        priya.person, add_instructor(), add_vehicle(), at("10:00"),
        enrolment=enrol(priya.person),
    )
    return log_in(priya).get("/api/learners/me/home").json()["next_lesson"]


@pytest.mark.parametrize("time", ["06:59:59", "07:00", "07:00:01"])
def test_move_at_cutoff_preserves_lesson_and_allowance(booked_lesson, priya, rohan, log_in, clock, time):
    client = log_in(priya)
    other = log_in(rohan)
    enrol(rohan.person, code="other-car-course")
    path = f"/api/lessons/{booked_lesson['id']}/move"
    (tomorrow,) = free_times(client, priya, TUESDAY + timedelta(days=1))
    clock.set(at(time))
    response = client.post(path, choice(tomorrow), format="json")

    home = client.get("/api/learners/me/home").json()
    assert home["lessons_left"] == 20
    assert home["next_lesson"]["id"] == booked_lesson["id"]
    if time == "07:00:01":
        assert response.status_code == 409
        assert response.json()["code"] == "PAST_CUTOFF"
        assert home["next_lesson"]["starts_at"] == booked_lesson["starts_at"]
        assert free_times(other, rohan) == []
    else:
        assert response.status_code == 200, response.json()
        assert home["next_lesson"] == response.json()
        assert response.json()["starts_at"] == tomorrow["starts_at"]
        assert starts(free_times(other, rohan)) == [at("10:00")]


def test_move_options_cover_a_week_either_side_never_in_the_past(priya, log_in, clock):
    day = TUESDAY + timedelta(days=5)
    lesson = add_lesson(
        priya.person, add_instructor(), add_vehicle(), at("10:00", day),
        enrolment=enrol(priya.person),
    )
    clock.set(at("10:01", TUESDAY - timedelta(days=3)))
    client = log_in(priya)
    path = f"/api/lessons/{lesson.pk}/move"
    options = client.get(path).json()["options"]
    assert options[0]["reason"]
    assert sorted(starts(options)) == [
        at("10:00", day + timedelta(days=offset)) for offset in range(-7, 8) if offset
    ]

    clock.set(at("10:01", TUESDAY))
    options = client.get(path).json()["options"]
    assert min(starts(options)) == at("10:00", TUESDAY + timedelta(days=1))


def test_taken_move_returns_three_nearest_times_and_keeps_the_old_booking(
    booked_lesson, priya, rohan, log_in, clock
):
    client = log_in(priya)
    other = log_in(rohan)
    enrol(rohan.person, code="other-car-course")
    path = f"/api/lessons/{booked_lesson['id']}/move"
    target = TUESDAY + timedelta(days=3)
    (option,) = free_times(client, priya, target)
    clock.set(at("07:00"))
    assert other.post("/api/lessons", selection(rohan, option), format="json").status_code == 201
    response = client.post(path, choice(option), format="json")

    assert response.status_code == 409
    assert response.json()["code"] == "SLOT_TAKEN"
    alternatives = starts(response.json()["options"])
    assert set(alternatives[:2]) == {at("10:00", target - timedelta(days=1)),
                                     at("10:00", target + timedelta(days=1))}
    assert len(alternatives) == 3
    assert abs(alternatives[2] - at("10:00", target)) == timedelta(days=2)
    assert free_times(other, rohan) == []
    assert client.get("/api/learners/me/home").json()["next_lesson"]["starts_at"] == booked_lesson["starts_at"]


def test_only_owner_can_move_and_school_changed_lessons_keep_cutoff_exception(
    priya, rohan, log_in, clock
):
    lesson = add_lesson(
        priya.person, add_instructor(), add_vehicle(), at("10:00"),
        enrolment=enrol(priya.person), changed_by_school=True,
    )
    clock.set(at("09:00"))
    path = f"/api/lessons/{lesson.pk}/move"
    client = log_in(priya)
    option = client.get(path).json()["options"][0]
    other = log_in(rohan)
    assert other.get(path).status_code == 403
    assert other.post(path, choice(option), format="json").status_code == 403
    assert client.post(path, choice(option), format="json").status_code == 200
