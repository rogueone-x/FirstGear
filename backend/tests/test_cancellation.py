import pytest

from .test_booking import free_times, selection
from .test_slots import add_instructor, add_lesson, add_vehicle, at, enrol, starts


@pytest.fixture
def booked_lesson(priya, log_in):
    add_vehicle()
    add_instructor()
    enrol(priya.person)
    client = log_in(priya)
    (option,) = free_times(client, priya)
    response = client.post("/api/lessons", selection(priya, option), format="json")
    assert response.status_code == 201
    return response.json()


def test_cancellation_at_cutoff_releases_slot_without_using_lesson(
    booked_lesson, priya, rohan, log_in, clock
):
    enrol(rohan.person, code="other-car-course")
    other = log_in(rohan)
    assert free_times(other, rohan) == []
    clock.set(at("07:00"))
    client = log_in(priya)
    response = client.post(f"/api/lessons/{booked_lesson['id']}/cancel")

    assert response.status_code == 200
    assert response.json()["uses_lesson"] is False
    assert client.get("/api/learners/me/home").json()["lessons_left"] == 20
    schedule = client.get(f"/api/learners/{priya.person_id}/lessons").json()
    assert schedule["upcoming"] == []
    assert schedule["past"][0]["status"] == "cancelled_by_learner"
    assert schedule["still_to_schedule"] == 20
    assert starts(free_times(other, rohan)) == [at("10:00")]


@pytest.mark.parametrize(("time", "uses_lesson"), [("06:59:59", False), ("07:00:01", True)])
def test_cancellation_applies_cutoff_and_updates_allowance(
    booked_lesson, priya, log_in, clock, time, uses_lesson
):
    clock.set(at(time))
    client = log_in(priya)
    path = f"/api/lessons/{booked_lesson['id']}/cancel"
    response = client.post(path, {"expected_uses_lesson": uses_lesson}, format="json")

    assert response.status_code == 200
    assert response.json()["uses_lesson"] is uses_lesson
    assert client.post(path).status_code == 422
    assert client.get("/api/learners/me/home").json()["lessons_left"] == (19 if uses_lesson else 20)


def test_cutoff_crossed_during_confirmation_requires_review(booked_lesson, priya, log_in, clock):
    clock.set(at("07:00:01"))
    client = log_in(priya)
    path = f"/api/lessons/{booked_lesson['id']}/cancel"
    response = client.post(path, {"expected_uses_lesson": False}, format="json")

    assert response.status_code == 409
    assert response.json()["code"] == "CANCELLATION_CHANGED"
    home = client.get("/api/learners/me/home").json()
    assert home["next_lesson"]["cancel_uses_lesson"] is True
    assert home["lessons_left"] == 20


def test_office_cancellation_is_free_and_learner_cannot_cancel_for_others(
    booked_lesson, priya, rohan, office, log_in, clock
):
    clock.set(at("09:00"))
    path = f"/api/lessons/{booked_lesson['id']}/cancel"
    assert log_in(rohan).post(path).status_code == 403
    response = log_in(office).post(path, {"reason": "No car is free"}, format="json")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled_by_school"
    assert response.json()["uses_lesson"] is False
    assert log_in(priya).get("/api/learners/me/home").json()["lessons_left"] == 20


def test_learner_can_cancel_school_changed_lesson_for_free(priya, log_in, clock):
    lesson = add_lesson(
        priya.person,
        add_instructor(),
        add_vehicle(),
        at("10:00"),
        enrolment=enrol(priya.person),
        changed_by_school=True,
    )
    clock.set(at("09:00"))
    response = log_in(priya).post(f"/api/lessons/{lesson.pk}/cancel")
    assert response.status_code == 200
    assert response.json()["uses_lesson"] is False


@pytest.mark.parametrize("status", ["completed", "no_show", "drafted", "cancelled_by_school"])
def test_non_confirmed_lesson_cannot_be_cancelled(priya, log_in, status):
    lesson = add_lesson(priya.person, add_instructor(), add_vehicle(), at("10:00"), status=status)
    assert log_in(priya).post(f"/api/lessons/{lesson.pk}/cancel").status_code == 422


def test_lesson_cannot_be_cancelled_once_it_starts(booked_lesson, priya, log_in, clock):
    clock.set(at("10:00"))
    client = log_in(priya)
    assert client.get("/api/learners/me/home").json()["next_lesson"]["can_cancel"] is False
    assert client.post(f"/api/lessons/{booked_lesson['id']}/cancel").status_code == 422
