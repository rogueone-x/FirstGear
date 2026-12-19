"""Booking at the HTTP seam, including two requests on separate PostgreSQL connections."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import connections

from accounts.models import Role, User

from .conftest import PASSWORD
from .test_slots import TUESDAY, add_instructor, add_vehicle, at, enrol, starts


def free_times(client, learner, day=TUESDAY):
    response = client.get("/api/slots", {"learner_id": learner.person_id, "from": day, "to": day})
    assert response.status_code == 200, response.json()
    return response.json()["options"]


def selection(learner, option):
    return {
        "kind": "course",
        "learner_id": str(learner.person_id),
        "instructor_id": option["instructor"]["id"],
        "vehicle_id": option["vehicle"]["id"],
        "starts_at": option["starts_at"],
    }


@pytest.mark.django_db(transaction=True)
def test_two_learners_trying_the_same_slot_get_one_booking_and_one_fresh_offer(
    priya, rohan, log_in
):
    add_vehicle()
    add_instructor()
    enrol(priya.person)
    enrol(rohan.person, code="car-licence")
    ready = Barrier(2, timeout=10)

    def try_booking(learner):
        try:
            client = log_in(learner)
            (option,) = free_times(client, learner)
            ready.wait()
            response = client.post("/api/lessons", selection(learner, option), format="json")
            return response.status_code, response.json()
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        booked, conflict = sorted(pool.map(try_booking, [priya, rohan]))

    assert booked[0] == 201
    assert booked[1]["status"] == "confirmed"
    assert conflict[0] == 409
    assert conflict[1]["code"] == "SLOT_TAKEN"
    alternatives = starts(conflict[1]["options"])
    assert at("10:00") not in alternatives
    assert at("10:00", TUESDAY + timedelta(days=1)) in alternatives


def test_booking_reserves_a_lesson_without_using_it_up(priya, log_in, clock):
    add_vehicle()
    instructor = add_instructor(hours=("09:45", "10:45"))
    priya.person.pickup_address = "12 Palm Lane"
    priya.person.save(update_fields=["pickup_address"])
    enrolment = enrol(priya.person)
    enrolment.included_lessons = 1
    enrolment.save(update_fields=["included_lessons"])
    client = log_in(priya)
    (option,) = free_times(client, priya)

    response = client.post("/api/lessons", selection(priya, option), format="json")
    assert response.status_code == 201
    path = f"/api/learners/{priya.person_id}/lessons"
    schedule = client.get(path).json()
    assert schedule["upcoming"] == [response.json()]
    assert schedule["upcoming"][0]["pickup_address"] == "12 Palm Lane"
    assert schedule["still_to_schedule"] == 0
    home = client.get("/api/learners/me/home").json()
    assert home["next_lesson"] == response.json()
    assert home["lessons_left"] == 1

    (tomorrow,) = free_times(client, priya, TUESDAY + timedelta(days=1))
    refusal = client.post("/api/lessons", selection(priya, tomorrow), format="json")
    assert refusal.status_code == 409
    assert refusal.json()["code"] == "NO_LESSONS_LEFT"

    clock.set(at("07:00"))
    (lesson,) = client.get(path).json()["upcoming"]
    assert lesson["can_move"] is True
    assert lesson["cancel_uses_lesson"] is False
    clock.advance(seconds=1)
    (lesson,) = client.get(path).json()["upcoming"]
    assert lesson["can_move"] is False
    assert lesson["cancel_uses_lesson"] is True

    clock.set(at("11:00"))
    teacher = User.objects.create_user(
        "deepa@example.com", PASSWORD, Role.INSTRUCTOR, instructor=instructor
    )
    assert log_in(teacher).post(f"/api/lessons/{lesson['id']}/complete", {}).status_code == 200
    assert client.get(path).json()["past"][0]["status"] == "completed"
    home = client.get("/api/learners/me/home").json()
    assert home.pop("tracks")["training"] == "Lessons complete"
    assert home.pop("next_step")["title"] == "Finish joining"
    assert home == {
        "next_lesson": None, "lessons_left": 0, "drafted_lessons": 0, "road_lesson_notice": None,
        "banners": [], "driving_test": None,
    }


def test_selection_is_checked_again_after_instructor_becomes_unavailable(priya, log_in):
    add_vehicle()
    deepa = add_instructor()
    enrol(priya.person)
    client = log_in(priya)
    (option,) = free_times(client, priya)
    deepa.shifts.filter(weekday=TUESDAY.weekday()).delete()

    response = client.post("/api/lessons", selection(priya, option), format="json")

    assert response.status_code == 409
    assert response.json()["code"] == "SLOT_TAKEN"
    assert at("10:00") not in starts(response.json()["options"])


def test_a_learner_cannot_read_or_book_another_learners_lessons(priya, rohan, log_in):
    add_vehicle()
    add_instructor()
    enrol(rohan.person)
    (option,) = free_times(log_in(rohan), rohan)
    client = log_in(priya)
    assert client.get(f"/api/learners/{rohan.person_id}/lessons").status_code == 403
    assert client.post("/api/lessons", selection(rohan, option), format="json").status_code == 403
