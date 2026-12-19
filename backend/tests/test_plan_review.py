"""What Office reviewed is what it applies, and who it still has to call, at the HTTP seam."""

from datetime import timedelta

import pytest

from automation.models import ContactOutcome
from fleet.models import Vehicle
from notifications import services as notifications
from notifications.models import Message
from scheduling.models import Lesson

from .test_monday_snapshot import client_for, demo_mode, demo_office, mode  # noqa: F401
from .test_recovery_plan import ALL_DAY, at, by_learner, get_plan, report, reviewed
from .test_recovery_plan import scene as car_7_scene  # noqa: F401
from .test_slots import add_instructor, add_lesson, add_vehicle, enrol


@pytest.fixture
def scene(car_7_scene):  # noqa: F811
    office, suresh, car_7 = car_7_scene
    return office, suresh, get_plan(office, report(suresh, car_7))


def url(plan, rest=""):
    return f"/api/recovery-plans/{plan['id']}{rest}"


def choose(office, plan, name, option, revision):
    item = by_learner(plan)[name]
    return office.put(
        url(plan, f"/items/{item['id']}"),
        {"chosen": option, "expected_review_revision": revision}, format="json",
    )


def set_clock(office, when):
    """Move the demo's own clock, which its scene runs on."""
    assert office.post("/api/demo/clock", {"now": when.isoformat()}).status_code == 200


def test_reading_and_calling_do_not_change_the_revision(scene):
    office, _, plan = scene
    set_clock(office, at("06:16"))
    again = office.get(url(plan)).json()
    assert again["now"] != plan["now"]
    assert again["review_revision"] == plan["review_revision"]


def test_approving_an_older_review_applies_nothing_and_returns_the_current_one(scene, mailoutbox):
    office, _, plan = scene
    changed = choose(office, plan, "Rohan", 1, plan["review_revision"]).json()
    assert changed["review_revision"] != plan["review_revision"]

    refusal = office.post(
        url(plan, "/approve"), {"expected_review_revision": plan["review_revision"]}
    )

    assert refusal.status_code == 409
    assert refusal.json()["code"] == "REVIEW_CHANGED"
    (current,) = refusal.json()["options"]
    assert current["review_revision"] == changed["review_revision"]
    assert all(not item["told"] for item in office.get(url(plan)).json()["items"])
    assert mailoutbox == []


def test_choosing_from_an_older_review_selects_nothing(scene):
    office, _, plan = scene
    choose(office, plan, "Rohan", 1, plan["review_revision"])
    refusal = choose(office, plan, "Priya", 1, plan["review_revision"])
    assert refusal.status_code == 409
    assert by_learner(refusal.json()["options"][0])["Priya"]["chosen"] == (
        by_learner(plan)["Priya"]["chosen"]
    )


def test_a_lesson_moved_by_hand_changes_the_review(scene):
    office, _, plan = scene
    lesson = Lesson.objects.get(pk=by_learner(plan)["Rohan"]["lesson"]["id"])
    Lesson.objects.filter(pk=lesson.pk).update(vehicle=Vehicle.objects.get(name="Car 9"))
    response = office.post(
        url(plan, "/approve"), {"expected_review_revision": plan["review_revision"]}
    )
    assert response.status_code == 409


def test_the_review_must_be_named(scene):
    office, _, plan = scene
    response = office.post(url(plan, "/approve"))
    assert (response.status_code, response.json()["field"]) == (422, "expected_review_revision")


# Contacts


@pytest.fixture
def failed(scene, monkeypatch):
    """An approved plan whose emails could not be sent."""
    office, suresh, plan = scene
    monkeypatch.setattr(notifications, "send_email", lambda **_: False)
    office.post(url(plan, "/approve"), reviewed(office, plan["id"]))
    return office, suresh, office.get(url(plan)).json()


def record(office, plan, outcome="reached", **subject):
    return office.post(url(plan, "/contact-outcomes"), {**subject, "outcome": outcome})


def contact_item(office):
    return [i for i in office.get("/api/attention").json() if i["kind"] == "plan-contact"]


def test_no_answer_leaves_the_call_owed_and_reached_resolves_it(failed):
    office, _, plan = failed
    assert len(plan["contacts"]) == 4 and all(row["needs_call"] for row in plan["contacts"])
    first = plan["contacts"][0]

    unanswered = record(office, plan, "no_answer", message_id=first["message_id"])
    assert unanswered.status_code == 201, unanswered.json()
    row = next(r for r in unanswered.json()["contacts"] if r["message_id"] == first["message_id"])
    assert row["needs_call"] and row["call"]["outcome"] == "no_answer"

    reached = record(office, plan, message_id=first["message_id"]).json()
    row = next(r for r in reached["contacts"] if r["message_id"] == first["message_id"])
    assert not row["needs_call"] and row["email_status"] == "failed"
    assert len(reached["unreached"]) == 3
    assert reached["review_revision"] == plan["review_revision"]


def test_calls_stay_in_the_queue_after_the_vehicle_returns(failed):
    office, suresh, plan = failed
    (listed,) = [i for i in office.get("/api/attention").json() if i["kind"] == "breakdown"]
    assert listed["context"]["contacts_needed"] == 4
    assert contact_item(office) == []
    office.post(f"/api/vehicles/{plan['cause']['vehicle']['id']}/return")
    (item,) = contact_item(office)
    assert item["context"] == {
        "subject": "recovery_plan", "subject_id": plan["id"], "task": "contact", "date": None,
        "leave_id": None, "paper": None, "learner_id": None, "test_id": None, "waiting": False,
        "contacts_needed": 4,
    }
    for row in plan["contacts"]:
        assert record(office, plan, message_id=row["message_id"]).status_code == 201
    assert contact_item(office) == []
    assert record(suresh, plan, message_id=plan["contacts"][0]["message_id"]).status_code == 403


def test_a_newer_message_starts_a_new_follow_up(failed):
    office, _, plan = failed
    first = plan["contacts"][0]
    record(office, plan, message_id=first["message_id"])
    old = Message.objects.get(pk=first["message_id"])
    Message.objects.create(
        person=old.person, lesson=old.lesson, recovery_plan=old.recovery_plan, kind=old.kind,
        subject="Again", body="Again", email_status="failed",
    )
    assert record(office, plan, message_id=first["message_id"]).json()["code"] == "CONTACT_CHANGED"
    row = next(
        r for r in office.get(url(plan)).json()["contacts"]
        if r["learner"] == first["learner"]
    )
    assert row["needs_call"] and row["call"] is None


def test_a_sent_message_needs_no_call(scene):
    office, _, plan = scene
    office.post(url(plan, "/approve"), reviewed(office, plan["id"]))
    contacts = office.get(url(plan)).json()["contacts"]
    assert {row["email_status"] for row in contacts} == {"sent"}
    assert not any(row["needs_call"] for row in contacts)


def test_exactly_one_subject_from_this_plan(failed):
    office, _, plan = failed
    message_id = plan["contacts"][0]["message_id"]
    assert record(office, plan).status_code == 422
    assert record(office, plan, message_id=message_id, waiting_item_id=1).status_code == 422
    assert record(office, plan, message_id=999999).status_code == 404
    assert record(office, plan, waiting_item_id=plan["items"][0]["id"]).status_code == 409
    assert not ContactOutcome.objects.exists()


def test_someone_waiting_is_first_and_their_call_is_kept(office, log_in, priya, clock):
    car, instructor = add_vehicle(), add_instructor(hours=ALL_DAY)
    enrol(priya.person)
    add_lesson(priya.person, instructor, car, at("10:00"))
    client = log_in(office)
    clock.set(at("10:05"))
    plan = get_plan(client, report(client, car.pk))
    assert plan["waiting"]["item_id"] == plan["items"][0]["id"]
    assert client.get("/api/attention").json()[0]["context"]["waiting"] is True
    answer = record(client, plan, waiting_item_id=plan["waiting"]["item_id"]).json()
    assert answer["waiting"]["call"]["outcome"] == "reached"
    clock.set(at("10:50"))
    assert client.get(url(plan)).json()["waiting"] is None


# Incidents for the instructor who reported them


def test_the_reporter_sees_progress_and_no_learner(scene):
    office, suresh, plan = scene
    path = f"/api/instructors/me/incidents/{plan['id']}"
    incident = suresh.get(path).json()
    assert incident == {
        "id": plan["id"], "vehicle": plan["cause"]["vehicle"],
        "reported_at": plan["cause"]["starts_at"], "state": "awaiting_office",
        "affected": 5, "remaining": 5, "returned_at": None,
    }
    assert suresh.get("/api/instructors/me/incidents").json() == [incident]
    office.post(url(plan, "/approve"), reviewed(office, plan["id"]))
    progress = suresh.get(path).json()
    assert (progress["state"], progress["remaining"]) == ("partly_decided", 1)
    office.post(f"/api/vehicles/{plan['cause']['vehicle']['id']}/return")
    assert suresh.get(path).json()["state"] == "decided"
    assert len(suresh.get("/api/instructors/me/incidents").json()) == 1
    set_clock(office, at("06:15") + timedelta(days=1))
    assert suresh.get("/api/instructors/me/incidents").json() == []


def test_only_the_reporter_may_read_an_incident(scene):
    client, _, plan = scene
    path = f"/api/instructors/me/incidents/{plan['id']}"
    anil = client.post("/api/demo/login-as", {"email": "anil@example.invalid"})
    other = client_for(anil.json()["token"])
    assert other.get(path).status_code == 404
    assert other.get("/api/instructors/me/incidents").json() == []
    assert client.get(path).status_code == 403


def test_a_second_report_does_not_claim_the_first(scene):
    office, suresh, plan = scene
    car = plan["cause"]["vehicle"]["id"]
    assert report(suresh, car, status=200)["reported_by_you"] is True
    assert report(office, car, status=200)["reported_by_you"] is False


# Today's plan for leave that started earlier


def test_preparing_today_approves_nothing_and_repeats_safely(office, log_in, priya, clock):
    car, instructor = add_vehicle(), add_instructor(hours=ALL_DAY)
    enrol(priya.person)
    tomorrow = at("10:00") + timedelta(days=1)
    lesson = add_lesson(priya.person, instructor, car, tomorrow)
    client = log_in(office)
    clock.set(at("06:00"))
    leave = client.post(
        f"/api/instructors/{instructor.pk}/leave",
        {"starts_at": at("08:00").isoformat(),
         "ends_at": (at("08:00") + timedelta(days=3)).isoformat(), "reason": "Sick"},
    ).json()
    leave_id = leave["leave"][0]["id"]
    path = f"/api/instructors/{instructor.pk}/leave/{leave_id}/prepare-today"
    assert client.post(path).json() == {"recovery_plan_id": None}
    assert [x["id"] for x in client.get(f"/api/instructors/{instructor.pk}").json()["affected_lessons"]] == [str(lesson.pk)]

    clock.set(at("06:00") + timedelta(days=1))
    plan_id = client.post(path).json()["recovery_plan_id"]
    assert plan_id and client.post(path).json() == {"recovery_plan_id": plan_id}
    lesson.refresh_from_db()
    assert (lesson.status, lesson.instructor_id) == ("confirmed", instructor.pk)
    assert client.post(f"/api/instructors/{instructor.pk}/leave/0/prepare-today").status_code == 404
    assert log_in(priya).post(path).status_code == 403
