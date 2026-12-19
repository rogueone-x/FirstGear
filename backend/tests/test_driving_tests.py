"""RTO appointments through the API, with the school clock and real slot constraints."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from threading import Barrier

import pytest
from django.db import connections

from scheduling.models import Lesson

from .test_booking import free_times, selection
from .test_recovery_plan import get_plan, report, reviewed
from .test_slots import add_instructor, add_lesson, add_vehicle, at, enrol

ISSUED = date(2026, 12, 18)
OPENS = date(2027, 1, 17)
EXPIRY = date(2027, 6, 18)


@pytest.fixture
def training(priya):
    enrolment = enrol(priya.person)
    enrolment.person.licences.update(issued_on=ISSUED, expires_on=EXPIRY)
    car = add_vehicle(name="Practice car")
    instructor = add_instructor(hours=("09:00", "13:00"))
    add_lesson(
        priya.person, instructor, car, at("10:00", date(2027, 1, 10)),
        enrolment=enrolment, status="completed", uses_lesson=True,
    )
    return enrolment, car, instructor


def rto_url(learner):
    return f"/api/learners/{learner.person_id}/tests"


def book(client, learner, day=OPENS, start="10:10"):
    return client.post(rto_url(learner), {
        "kind": "driving", "starts_at": at(start, day).isoformat(),
    })


@pytest.mark.parametrize(("day", "status"), [
    (OPENS - timedelta(days=1), 409), (OPENS, 201),
    (EXPIRY, 201), (EXPIRY + timedelta(days=1), 409),
])
def test_eligibility_uses_appointment_date_not_booking_date(
    training, office, priya, log_in, day, status, mailoutbox,
):
    response = book(log_in(office), priya, day)
    assert response.status_code == status, response.json()
    if status == 409:
        assert response.json()["code"] == "NEEDS_LICENCE"
        assert not priya.person.rto_tests.exists()
    assert mailoutbox == []


def test_practised_car_and_instructor_block_other_lessons_without_using_allowance(
    training, office, priya, rohan, log_in,
):
    enrolment, car, instructor = training
    other_car = add_vehicle(name="Other car")
    other_instructor = add_instructor(name="Other instructor", hours=("09:00", "13:00"))
    # A later missed lesson, a test, and a future booking don't count as practice.
    add_lesson(priya.person, instructor, other_car, at("15:00", date(2027, 1, 10)), status="no_show")
    add_lesson(
        priya.person, other_instructor, other_car, at("17:00", date(2027, 1, 10)),
        kind="test", status="completed",
    )
    add_lesson(priya.person, other_instructor, other_car, at("10:00", OPENS + timedelta(days=1)))
    enrol(rohan.person, code="car-licence")
    client, learner = log_in(office), log_in(priya)
    path = f"/api/learners/{priya.person_id}/lessons"
    before = learner.get(path).json()["still_to_schedule"]
    response = book(client, priya)
    assert response.status_code == 201, response.json()
    test = response.json()
    reservation = test["lesson"]
    assert test["test_on"] == OPENS.isoformat()
    assert reservation["vehicle"]["id"] == str(car.pk)
    assert reservation["instructor"]["id"] == str(instructor.pk)
    assert datetime.fromisoformat(reservation["starts_at"]) == at("10:10", OPENS)
    assert datetime.fromisoformat(reservation["ends_at"]) == at("11:10", OPENS)
    assert learner.get(f"/api/learners/{priya.person_id}/licence").json()["tests"] == [test]
    schedule = learner.get(path).json()
    assert schedule["still_to_schedule"] == before
    upcoming = schedule["upcoming"][0]
    assert upcoming["kind"] == "test"
    assert not upcoming["can_move"] and not upcoming["can_cancel"]
    assert upcoming["number"] is None
    assert learner.get("/api/learners/me/home").json()["lessons_left"] == enrolment.included_lessons - 1
    assert free_times(client, priya, OPENS) == []  # ONE_A_DAY even outside the test hour

    for instructor_id, vehicle_id in ((instructor.pk, other_car.pk), (other_instructor.pk, car.pk)):
        conflict = client.post("/api/lessons", {
            "kind": "course",
            "learner_id": rohan.person_id,
            "starts_at": at("10:15", OPENS).isoformat(),
            "instructor_id": instructor_id,
            "vehicle_id": vehicle_id,
        })
        assert conflict.status_code == 409, conflict.json()
        assert conflict.json()["code"] == "SLOT_TAKEN"
    options = free_times(client, rohan, OPENS)
    option = next(option for option in options if option["starts_at"] == at("10:15", OPENS).isoformat())
    assert client.post("/api/lessons", selection(rohan, option)).status_code == 201

    change = {
        "starts_at": at("11:15", OPENS).isoformat(),
        "vehicle_id": other_car.pk,
        "instructor_id": instructor.pk,
    }
    assert learner.post(f"/api/lessons/{upcoming['id']}/move", change).status_code == 422
    assert learner.post(f"/api/lessons/{upcoming['id']}/cancel").status_code == 422


def test_office_can_choose_a_different_car_by_hand_but_the_rto_time_stays_fixed(
    training, office, priya, log_in,
):
    replacement = add_vehicle(name="Replacement car")
    client = log_in(office)
    response = book(client, priya)  # 10:10 is fixed by the RTO, off the lesson grid.
    assert response.status_code == 201, response.json()
    test = response.json()
    path = f"/api/lessons/{test['lesson']['id']}"
    (option,) = client.get(f"{path}/move").json()["options"]
    assert option["vehicle"]["id"] == str(replacement.pk)
    assert option["starts_at"] == test["lesson"]["starts_at"]
    change = {
        "vehicle_id": option["vehicle"]["id"],
        "instructor_id": option["instructor"]["id"],
        "starts_at": option["starts_at"],
    }
    assert client.post(f"{path}/move", change).json()["field"] == "reason"
    assert client.post(f"{path}/move", {
        **change, "starts_at": at("11:15", OPENS).isoformat(), "reason": "Car needed",
    }).json()["field"] == "starts_at"
    moved = client.post(f"{path}/move", {**change, "reason": "Car needed"})
    assert moved.status_code == 200, moved.json()
    assert moved.json()["vehicle"]["id"] == str(replacement.pk)

    assert client.post(f"{path}/cancel", {"reason": "Learner is bringing a car"}).status_code == 200
    (appointment,) = client.get(f"/api/learners/{priya.person_id}/licence").json()["tests"]
    assert appointment["result"] == "pending"
    assert appointment["test_on"] == test["test_on"]
    assert appointment["lesson"]["status"] == "cancelled_by_school"


def test_recovers_only_after_office_chooses_and_approves_same_time_car(
    training, office, priya, log_in, clock, mailoutbox,
):
    _, car, _ = training
    replacement = add_vehicle(name="Replacement car")
    client = log_in(office)
    response = book(client, priya)
    assert response.status_code == 201, response.json()
    test = response.json()
    clock.set(at("09:00", OPENS))
    plan = get_plan(client, report(client, car.pk))
    (item,) = plan["items"]
    assert item["chosen"] is None
    assert "needs your decision" in item["decision_reason"]
    assert item["options"]
    assert all(option["starts_at"] == test["lesson"]["starts_at"] for option in item["options"])
    path = f"/api/recovery-plans/{plan['id']}"
    licence_path = f"/api/learners/{priya.person_id}/licence"
    assert client.post(f"{path}/approve", reviewed(client, plan["id"])).json()["undecided"] == [item["id"]]
    waiting = {**test, "reservation": "replacement_pending"}
    assert client.get(licence_path).json()["tests"] == [waiting]
    assert client.put(f"{path}/items/{item['id']}", {"chosen": 0, **reviewed(client, plan["id"])}).status_code == 200
    assert client.get(licence_path).json()["tests"] == [waiting]
    assert client.post(f"{path}/approve", reviewed(client, plan["id"])).json()["applied"] == [item["id"]]
    (updated,) = client.get(licence_path).json()["tests"]
    assert updated["lesson"]["vehicle"]["id"] == str(replacement.pk)
    assert updated["lesson"]["starts_at"] == test["lesson"]["starts_at"]
    assert mailoutbox == []


def test_results_and_attempts_resolve_or_restore_attention_immediately(
    training, office, priya, log_in, clock, mailoutbox,
):
    client = log_in(office)
    key = f"driving-test-open:{priya.person_id}"

    def attention_keys():
        return {item["key"] for item in client.get("/api/attention").json()}

    clock.set(at("09:00", OPENS))
    assert key in attention_keys()
    first = book(client, priya).json()
    assert first["attempt"] == 1
    assert book(client, priya).json() == first  # Safe retry of the booking
    assert key not in attention_keys()
    result_path = f"/api/tests/{first['id']}/result"
    assert client.post(result_path, {"result": "failed"}).status_code == 422
    clock.set(at("11:15", OPENS))
    failed = client.post(result_path, {"result": "failed"})
    assert failed.status_code == 200, failed.json()
    assert failed.json()["result"] == "failed"
    assert failed.json()["lesson"]["status"] == "completed"
    lesson = Lesson.objects.get(pk=first["lesson"]["id"])
    assert lesson.status == "completed" and not lesson.uses_lesson
    assert key in attention_keys()

    tomorrow = OPENS + timedelta(days=1)
    second = book(client, priya, tomorrow).json()
    assert second["attempt"] == 2
    assert key not in attention_keys()
    clock.set(at("11:15", tomorrow))
    passed = client.post(f"/api/tests/{second['id']}/result", {"result": "passed"})
    assert passed.status_code == 200 and passed.json()["result"] == "passed"
    assert key not in attention_keys()
    assert log_in(priya).get("/api/learners/me/home").json()["lessons_left"] == 19
    assert mailoutbox == []


def test_online_licence_test_is_date_only_and_office_only(training, office, priya, log_in, api):
    client, learner = log_in(office), log_in(priya)
    path = rto_url(priya)
    body = {"kind": "learners", "test_on": "2027-01-11", "result": "passed"}
    assert api.post(path, body).status_code == 401
    assert learner.post(path, body).status_code == 403
    assert book(learner, priya).status_code == 403
    response = client.post(path, body)
    assert response.status_code == 201
    result = response.json()
    assert result == {"id": result["id"], "attempt": 1, "lesson": None, "reservation": None, **body}
    assert client.post(path, body).json() == result
    assert learner.post(f"/api/tests/{result['id']}/result", {"result": "failed"}).status_code == 403
    assert learner.get(f"/api/learners/{priya.person_id}/licence").json()["tests"] == [result]


def test_date_only_driving_test_can_gain_reservation_without_another_attempt(
    training, priya, office, log_in,
):
    existing = priya.person.rto_tests.create(kind="driving", test_on=OPENS)
    client = log_in(office)
    path = f"/api/learners/{priya.person_id}/licence"
    assert client.get(path).json()["tests"][0]["lesson"] is None
    response = book(client, priya)
    assert response.status_code == 200, response.json()
    assert response.json()["id"] == str(existing.pk)
    assert response.json()["lesson"]


@pytest.mark.django_db(transaction=True)
def test_competing_tests_cannot_reserve_same_car(training, office, priya, rohan, log_in):
    _, car, instructor = training
    enrol(rohan.person, code="car-licence")
    add_lesson(rohan.person, instructor, car, at("12:00", date(2027, 1, 10)), status="completed")
    add_vehicle(name="Unfamiliar car")
    add_instructor(name="Second instructor", hours=("09:00", "13:00"))
    ready = Barrier(2, timeout=10)

    def try_booking(learner):
        try:
            client = log_in(office)
            ready.wait()
            response = book(client, learner)
            return response.status_code, response.json()
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        reserved, conflict = sorted(pool.map(try_booking, [priya, rohan]))

    assert reserved[0] == 201
    assert conflict[0] == 409
    assert conflict[1]["code"] == "SLOT_TAKEN"
    assert Lesson.objects.filter(kind="test").count() == 1


def test_a_cancelled_reservation_can_be_made_again_at_the_same_time(
    training, office, priya, log_in, clock,
):
    client = log_in(office)
    test = book(client, priya).json()
    assert test["reservation"] == "reserved"
    path = f"/api/tests/{test['id']}/reserve-car"
    assert client.post(path).status_code == 422
    client.post(f"/api/lessons/{test['lesson']['id']}/cancel", {"reason": "Car needed"})
    licence_path = f"/api/learners/{priya.person_id}/licence"
    (cancelled,) = client.get(licence_path).json()["tests"]
    assert cancelled["reservation"] == "cancelled"
    assert log_in(priya).post(path).status_code == 403

    again = client.post(path)

    assert again.status_code == 200, again.json()
    (updated,) = client.get(licence_path).json()["tests"]
    assert updated["id"] == test["id"]
    assert updated["reservation"] == "reserved"
    assert updated["lesson"]["id"] != test["lesson"]["id"]
    assert updated["lesson"]["starts_at"] == test["lesson"]["starts_at"]
    home = log_in(priya).get("/api/learners/me/home").json()
    assert home["driving_test"]["reservation"] == "reserved"


def test_no_car_free_leaves_the_appointment_and_its_cancelled_reservation(
    training, office, priya, log_in,
):
    _, car, _ = training
    client = log_in(office)
    test = book(client, priya).json()
    client.post(f"/api/lessons/{test['lesson']['id']}/cancel", {"reason": "Car needed"})
    report(client, car.pk)
    assert client.post(f"/api/tests/{test['id']}/reserve-car").status_code == 409
    (still,) = client.get(f"/api/learners/{priya.person_id}/licence").json()["tests"]
    assert (still["reservation"], still["result"]) == ("cancelled", "pending")


def test_a_broken_down_car_makes_a_replacement_pending(training, office, priya, log_in):
    _, car, _ = training
    client = log_in(office)
    book(client, priya)
    report(client, car.pk)
    (test,) = client.get(f"/api/learners/{priya.person_id}/licence").json()["tests"]
    assert test["reservation"] == "replacement_pending"
    detail = client.get(f"/api/vehicles/{car.pk}").json()
    assert detail["affected_lessons"][0]["reasons"] == ["out_of_service"]
    assert detail["breakdowns"][0]["recovery_plan_id"]
