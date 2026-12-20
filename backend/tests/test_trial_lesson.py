from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from threading import Barrier

import pytest
from django.db import connections

from accounts.models import Role, User
from courses.models import Course, Enrolment
from learners.models import Person
from scheduling.models import Lesson

from .conftest import PASSWORD, TUESDAY
from .test_enquiries import DATA
from .test_slots import add_instructor, add_vehicle, at, enrol, starts

pytestmark = pytest.mark.django_db


@pytest.fixture
def office_api(log_in, office):
    return log_in(office)


def enquiry(client, **details):
    response = client.post("/api/enquiries", {**DATA, **details})
    assert response.status_code == 201
    return response.json()["id"]


def record_licence(client, person, issued_on=date(2026, 7, 12), kind="learners"):
    details = {"number": "DEMO-26", "issued_on": issued_on.isoformat(), "kind": kind}
    if kind == "full":
        details["expires_on"] = "2028-01-12"
    return client.post(f"/api/learners/{person}/licences", details)


def slots(client, person, day=TUESDAY):
    return client.get("/api/slots", {"learner_id": person, "kind": "trial", "from": day, "to": day})


def selection(person, instructor, vehicle, start):
    return {
        "kind": "trial",
        "learner_id": person,
        "instructor_id": instructor,
        "vehicle_id": vehicle,
        "starts_at": start.isoformat(),
    }


@pytest.mark.parametrize(("vehicle_type", "minutes"), [("car", 45), ("scooter", 30)])
def test_trial_booking_from_enquiry_uses_standard_duration_and_pickup(
    office_api, vehicle_type, minutes, mailoutbox
):
    person = enquiry(office_api, wants=vehicle_type)
    vehicle = add_vehicle(vehicle_type)
    end = "10:45" if vehicle_type == "car" else "10:30"
    instructor = add_instructor(hours=("09:45", end), types=(vehicle_type,))
    assert record_licence(office_api, person).status_code == 201

    (option,) = slots(office_api, person).json()["options"]
    assert starts([option]) == [at("10:00")]  # 09:45 is too early with a pick-up.
    booking = office_api.post(
        "/api/lessons", selection(person, instructor.pk, vehicle.pk, at("10:00"))
    )
    assert booking.status_code == 201
    trial = booking.json()
    assert trial["kind"] == "trial"
    assert trial["status"] == "confirmed"
    assert trial["number"] is None
    assert trial["pickup_address"] == DATA["pickup_address"]
    assert datetime.fromisoformat(trial["ends_at"]) - at("10:00") == timedelta(minutes=minutes)
    saved = Lesson.objects.get(pk=trial["id"])
    assert saved.enrolment_id is None
    assert saved.busy.lower == at("09:45")
    assert not saved.uses_lesson
    assert not Enrolment.objects.filter(person_id=person).exists()
    assert mailoutbox == []

    details = office_api.get(f"/api/enquiries/{person}").json()
    assert details["is_enquiry"] and details["trial_lesson"] == trial
    day = office_api.get("/api/day", {"date": TUESDAY}).json()
    assert [(row["id"], row["kind"]) for row in day["lessons"]] == [(trial["id"], "trial")]

    # Another person can't book either shared resource during the trial.
    other = enquiry(office_api, phone="9876543211", wants=vehicle_type, pickup_address="")
    assert record_licence(office_api, other).status_code == 201
    assert slots(office_api, other).json()["options"] == []
    duplicate = office_api.post(
        "/api/lessons", selection(person, instructor.pk, vehicle.pk, at("10:00"))
    )
    assert (duplicate.status_code, duplicate.json()["code"]) == (409, "ALREADY_EXISTS")


def test_trial_requires_recorded_learner_licence_on_lesson_date(office_api, priya, log_in):
    person = enquiry(office_api, pickup_address="")
    instructor, vehicle = add_instructor(), add_vehicle()
    choice = selection(person, instructor.pk, vehicle.pk, at("10:00"))
    learner = log_in(priya)
    assert slots(learner, priya.person_id).status_code == 403
    assert (
        learner.post("/api/lessons", {**choice, "learner_id": priya.person_id}).status_code == 403
    )

    for licence_kind in (None, "full"):
        if licence_kind:
            assert record_licence(office_api, person, kind=licence_kind).status_code == 201
        result = slots(office_api, person).json()
        assert result["options"] == []
        assert "LICENCE_VALID" in result["closest"][0]["breaks"]
        refusal = office_api.post("/api/lessons", choice)
        assert (refusal.status_code, refusal.json()["code"]) == (409, "NEEDS_LICENCE")

    assert record_licence(office_api, person).status_code == 201
    assert starts(slots(office_api, person).json()["options"]) == [at("10:00")]
    day_after_expiry = TUESDAY + timedelta(days=1)
    assert slots(office_api, person, day_after_expiry).json()["options"] == []
    refusal = office_api.post(
        "/api/lessons", {**choice, "starts_at": at("10:00", day_after_expiry).isoformat()}
    )
    assert (refusal.status_code, refusal.json()["code"]) == (409, "NEEDS_LICENCE")
    assert not Lesson.objects.exists()


def test_trial_rechecks_needs_and_can_be_moved_and_cancelled(office_api):
    person = enquiry(office_api, pickup_address="")
    instructor, vehicle = add_instructor(), add_vehicle()
    next_day = TUESDAY + timedelta(days=1)
    assert record_licence(office_api, person, date(2026, 12, 1)).status_code == 201
    assert starts(slots(office_api, person).json()["options"]) == [at("10:00")]
    instructor.shifts.filter(weekday=TUESDAY.weekday()).delete()
    choice = selection(person, instructor.pk, vehicle.pk, at("10:00"))
    refusal = office_api.post("/api/lessons", choice)
    assert (refusal.status_code, refusal.json()["code"]) == (409, "SLOT_TAKEN")
    assert starts(refusal.json()["options"])[0] == at("10:00", next_day)

    choice["starts_at"] = at("10:00", next_day).isoformat()
    booked = office_api.post("/api/lessons", choice)
    assert booked.status_code == 201
    path = f"/api/lessons/{booked.json()['id']}"
    options = office_api.get(f"{path}/move", {"day": next_day + timedelta(days=1)}).json()
    (option,) = options["options"]
    moved = office_api.post(
        f"{path}/move", {**choice, "starts_at": option["starts_at"], "reason": "New day agreed"}
    )
    assert moved.status_code == 200
    assert moved.json()["starts_at"] == option["starts_at"]
    cancelled = office_api.post(f"{path}/cancel", {"reason": "Plans changed"})
    assert cancelled.json()["status"] == "cancelled_by_school"
    assert cancelled.json()["uses_lesson"] is False
    refused = office_api.post("/api/lessons", choice)
    assert (refused.status_code, refused.json()["code"]) == (409, "ALREADY_EXISTS")


@pytest.mark.parametrize("action", ["complete", "no-show", "cancel"])
def test_trial_stays_in_history_with_no_impact_on_course(
    office_api, action, log_in, clock, mailoutbox
):
    person_id = enquiry(office_api, pickup_address="")
    instructor, vehicle = add_instructor(), add_vehicle()
    assert record_licence(office_api, person_id).status_code == 201
    booked = office_api.post(
        "/api/lessons", selection(person_id, instructor.pk, vehicle.pk, at("10:00"))
    ).json()
    person = Person.objects.get(pk=person_id)
    # Enrolment's write endpoint is a separate ticket; keep the same person.
    course = Course.objects.create(
        code="car-learner", name="Car", price_paise=750000, lesson_minutes=45, vehicle_type="car"
    )
    Enrolment.objects.create(person=person, course=course, price_paise=750000, included_lessons=20)
    learner = log_in(
        User.objects.create_user("asha@example.invalid", PASSWORD, Role.LEARNER, person=person)
    )
    lessons = f"/api/learners/{person_id}/lessons"
    assert learner.get("/api/learners/me/home").json()["next_lesson"]["id"] == booked["id"]
    assert learner.get(lessons).json()["still_to_schedule"] == 20
    path = f"/api/lessons/{booked['id']}/{action}"
    if action == "cancel":
        clock.set(at("09:30"))
        result = learner.post(path, {"expected_uses_lesson": False})
    else:
        clock.set(at("10:45"))
        teacher = User.objects.create_user(
            "deepa@example.invalid", PASSWORD, Role.INSTRUCTOR, instructor=instructor
        )
        result = log_in(teacher).post(path, {})
    assert result.status_code == 200
    assert result.json()["uses_lesson"] is False
    schedule = learner.get(lessons).json()
    assert schedule["still_to_schedule"] == 20
    (trial,) = schedule["past"]
    assert (trial["id"], trial["kind"], trial["number"]) == (booked["id"], "trial", None)
    assert trial["status"] == result.json()["status"]
    assert learner.get("/api/learners/me/home").json()["lessons_left"] == 20
    detail = office_api.get(f"/api/enquiries/{person_id}").json()
    assert not detail["is_enquiry"]
    assert detail["trial_lesson"] == trial
    assert mailoutbox == []


@pytest.mark.parametrize(("chosen", "minutes"), [("car", 45), ("scooter", 30)])
def test_someone_who_wants_both_has_the_trial_office_chooses(office_api, chosen, minutes):
    person = enquiry(office_api, wants="both", pickup_address="")
    assert office_api.get(f"/api/enquiries/{person}").json()["wants"] == "both"
    vehicles = {kind: add_vehicle(kind, name=kind) for kind in ("car", "scooter")}
    instructor = add_instructor(types=("car", "scooter"))
    assert record_licence(office_api, person).status_code == 201

    unsaid = slots(office_api, person)
    assert (unsaid.status_code, unsaid.json()["field"]) == (422, "vehicle_type")
    query = {"learner_id": person, "kind": "trial", "from": TUESDAY, "to": TUESDAY}
    options = office_api.get("/api/slots", {**query, "vehicle_type": chosen}).json()["options"]
    assert {option["vehicle"]["id"] for option in options} == {str(vehicles[chosen].pk)}

    choice = selection(person, instructor.pk, vehicles[chosen].pk, at("10:00"))
    taken = office_api.post("/api/lessons", {**choice, "starts_at": at("05:00").isoformat()})
    assert taken.json()["code"] == "SLOT_TAKEN"
    assert {row["vehicle"]["id"] for row in taken.json()["options"]} == {str(vehicles[chosen].pk)}
    trial = office_api.post("/api/lessons", choice)
    assert trial.status_code == 201
    assert datetime.fromisoformat(trial.json()["ends_at"]) - at("10:00") == timedelta(
        minutes=minutes
    )


def test_trial_type_must_match_the_one_vehicle_wanted(office_api):
    person = enquiry(office_api, wants="car")
    query = {"learner_id": person, "from": TUESDAY, "to": TUESDAY, "vehicle_type": "scooter"}
    for kind in ("trial", "course"):
        refused = office_api.get("/api/slots", {**query, "kind": kind})
        assert (refused.status_code, refused.json()["field"]) == (422, "vehicle_type")


def test_an_enrolled_person_without_a_trial_cannot_book_one(office_api, priya):
    enrol(priya.person)
    assert slots(office_api, priya.person_id).status_code == 422
    result = office_api.post("/api/lessons", selection(priya.person_id, 1, 1, at("10:00")))
    assert result.status_code == 422


@pytest.mark.django_db(transaction=True)
def test_simultaneous_trial_bookings_on_different_dates_only_book_once(office_api, office, log_in):
    person = enquiry(office_api, pickup_address="")
    instructor, vehicle = add_instructor(), add_vehicle()
    assert record_licence(office_api, person, date(2026, 12, 1)).status_code == 201
    ready = Barrier(2, timeout=10)

    def book(day):
        try:
            client = log_in(office)
            ready.wait()
            return client.post(
                "/api/lessons", selection(person, instructor.pk, vehicle.pk, at("10:00", day))
            )
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(book, [TUESDAY, TUESDAY + timedelta(days=1)]))
    booked, refused = sorted(results, key=lambda result: result.status_code)
    assert booked.status_code == 201
    assert (refused.status_code, refused.json()["code"]) == (409, "ALREADY_EXISTS")
    assert Lesson.objects.filter(person_id=person).count() == 1
