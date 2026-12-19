"""Office changes a lesson by hand, and what its learner can then do, at the HTTP seam."""

from datetime import timedelta

import pytest

from scheduling.models import LessonChange

from .test_move_lesson import choice
from .test_recovery_plan import reviewed
from .test_slots import TUESDAY, add_instructor, add_lesson, add_vehicle, at, enrol, starts

WEDNESDAY = TUESDAY + timedelta(days=1)


@pytest.fixture
def deepa(db):
    return add_instructor(is_woman=True)


@pytest.fixture
def car(db):
    return add_vehicle()


@pytest.fixture
def lesson(priya, deepa, car):
    """Priya's, on Tuesday at 10:00 AM with Deepa in Car 1."""
    return add_lesson(priya.person, deepa, car, at("10:00"), enrolment=enrol(priya.person))


def slots_on(client, lesson, day):
    response = client.get(f"/api/lessons/{lesson.pk}/move", {"day": day})
    assert response.status_code == 200, response.json()
    return response.json()["options"]


def move(client, lesson, option, **extra):
    return client.post(
        f"/api/lessons/{lesson.pk}/move", {**choice(option), **extra}, format="json"
    )


def cancel(client, lesson, **extra):
    return client.post(f"/api/lessons/{lesson.pk}/cancel", extra, format="json")


def next_lesson(client):
    return client.get("/api/learners/me/home").json()["next_lesson"]


@pytest.mark.django_db(transaction=True)
def test_manual_changes_notify_only_the_affected_learner(lesson, priya, rohan, office, log_in, mailoutbox):
    lesson.person.email = priya.email
    lesson.person.save()
    staff, learner, other = map(log_in, (office, priya, rohan))
    home = "/api/learners/me/home"
    (option,) = slots_on(staff, lesson, WEDNESDAY)
    assert move(staff, lesson, option).status_code == 422
    assert not mailoutbox and not learner.get(home).json()["banners"]
    moved = move(staff, lesson, option, reason="Private staff note")
    assert moved.status_code == 200 and "call_phone" not in moved.json()
    assert move(staff, lesson, option, reason="Retry").status_code == 409
    cancelled = cancel(staff, lesson, reason="Private staff note")
    assert cancelled.status_code == 200 and "call_phone" not in cancelled.json()
    assert cancel(staff, lesson, reason="Retry").status_code == 422
    assert not other.get(home).json()["banners"]
    cancellation, change = learner.get(home).json()["banners"]
    assert "Before: Tuesday, 12 January at 10:00 AM" in change["text"]
    assert "Now: Wednesday, 13 January at 10:00 AM with Deepa in Car 1" in change["text"]
    assert "cancelled" in cancellation["text"] and "Wednesday, 13 January" in cancellation["text"]
    assert len(mailoutbox) == 2
    for email, banner in zip(mailoutbox, [change, cancellation], strict=True):
        assert email.to == [priya.email] and email.body == banner["text"]
        assert "Private staff note" not in email.body
        assert banner["lesson_id"] == str(lesson.pk)


@pytest.mark.django_db(transaction=True)
def test_office_can_call_after_failed_or_skipped_mail(lesson, priya, office, log_in, monkeypatch):
    staff = log_in(office)
    (option,) = slots_on(staff, lesson, WEDNESDAY)
    moved = move(staff, lesson, option, reason="Unavailable")
    assert moved.json()["call_phone"] == priya.person.phone
    lesson.person.email = priya.email
    lesson.person.save()
    monkeypatch.setattr("notifications.services.send_email", lambda **kwargs: False)
    cancelled = cancel(staff, lesson, reason="Unavailable")
    assert cancelled.json()["call_phone"] == priya.person.phone
    lesson.refresh_from_db()
    assert lesson.status == "cancelled_by_school"
    assert len(log_in(priya).get("/api/learners/me/home").json()["banners"]) == 2


def test_learner_changes_do_not_send_school_messages(lesson, priya, log_in, mailoutbox):
    learner = log_in(priya)
    option = learner.get(f"/api/lessons/{lesson.pk}/move").json()["options"][0]
    assert move(learner, lesson, option).status_code == 200
    assert cancel(learner, lesson).status_code == 200
    assert not learner.get("/api/learners/me/home").json()["banners"]
    assert not mailoutbox


def test_office_moves_a_lesson_after_the_cutoff_and_records_who_and_why(
    lesson, office, log_in, clock
):
    clock.set(at("09:59"))
    client = log_in(office)
    (option,) = slots_on(client, lesson, WEDNESDAY)

    response = move(client, lesson, option, reason="Deepa has a clinic visit")

    assert response.status_code == 200, response.json()
    assert response.json()["id"] == str(lesson.pk)
    assert starts([response.json()]) == [at("10:00", WEDNESDAY)]
    assert response.json()["changed_by_school"] is True
    change = LessonChange.objects.get(lesson=lesson)
    assert (change.changed_by, change.reason) == (office, "Deepa has a clinic visit")
    assert (change.old_starts_at, change.new_starts_at) == (at("10:00"), at("10:00", WEDNESDAY))


@pytest.mark.parametrize("reason", [None, "", "  "])
def test_office_has_to_say_why(lesson, office, log_in, reason):
    client = log_in(office)
    (option,) = slots_on(client, lesson, WEDNESDAY)
    extra = {} if reason is None else {"reason": reason}

    for response in (move(client, lesson, option, **extra), cancel(client, lesson, **extra)):
        assert response.status_code == 422
        assert response.json()["field"] == "reason"
    assert slots_on(client, lesson, TUESDAY) == []  # Still in the only slot there is


def test_office_can_change_only_the_vehicle_or_the_instructor(lesson, deepa, office, log_in):
    add_vehicle(name="Car 2")
    add_instructor("Suresh")
    client = log_in(office)

    options = slots_on(client, lesson, TUESDAY)

    assert {(o["instructor"]["name"], o["vehicle"]["name"]) for o in options} == {
        ("Deepa", "Car 2"), ("Suresh", "Car 1"), ("Suresh", "Car 2"),
    }
    with_deepa = next(o for o in options if o["instructor"]["name"] == "Deepa")
    response = move(client, lesson, with_deepa, reason="Car 1 is needed for a test")
    assert response.status_code == 200
    assert response.json()["vehicle"]["name"] == "Car 2"


def cant_do_wednesdays(person, deepa):
    person.availability.create(
        kind="cant", weekday=WEDNESDAY.weekday(), from_time="09:00", to_time="12:00"
    )


def needs_a_woman(person, deepa):
    person.woman_instructor_must = True
    person.save()
    deepa.is_woman = False
    deepa.save()


def has_another_lesson_that_day(person, deepa):
    add_lesson(
        person,
        add_instructor("Meera", hours=("15:00", "15:45")),
        add_vehicle("scooter", name="Scooter 1"),
        at("15:00", WEDNESDAY),
    )


@pytest.mark.parametrize(
    ("break_need", "need"),
    [
        (cant_do_wednesdays, "LEARNER_AVAILABLE"),
        (needs_a_woman, "WOMAN_INSTRUCTOR"),
        (has_another_lesson_that_day, "ONE_A_DAY"),
    ],
)
def test_office_may_override_a_need_the_learner_agrees_to_give_up(
    lesson, priya, deepa, office, log_in, break_need, need
):
    break_need(priya.person, deepa)
    client = log_in(office)
    option = next(
        o for o in slots_on(client, lesson, WEDNESDAY) if o["instructor"]["name"] == "Deepa"
    )
    assert option["breaks"] == [need]

    unaware = move(client, lesson, option, reason="Agreed by phone")
    assert unaware.status_code == 409
    assert unaware.json()["code"] == "SLOT_TAKEN"
    assert any(o["breaks"] == [need] for o in unaware.json()["options"])

    response = move(client, lesson, option, reason="Agreed by phone", override=[need])
    assert response.status_code == 200, response.json()
    assert starts([response.json()]) == [at("10:00", WEDNESDAY)]


def test_slots_that_meet_every_need_come_first(lesson, priya, office, log_in):
    # Suresh would otherwise win, having taught Priya last.
    suresh = add_instructor("Suresh")
    add_lesson(priya.person, suresh, add_vehicle(name="Car 2"), at("06:00", TUESDAY - timedelta(1)))
    priya.person.woman_instructor_must = True
    priya.person.save()

    options = slots_on(log_in(office), lesson, WEDNESDAY)

    assert [(o["instructor"]["name"], o["breaks"]) for o in options] == [
        ("Deepa", []), ("Suresh", ["WOMAN_INSTRUCTOR"]),
    ]


@pytest.mark.parametrize("need", ["VEHICLE_FIT", "INSTRUCTOR_FREE", "LICENCE_VALID", "NONSENSE"])
def test_no_other_need_can_be_overridden(lesson, office, log_in, need):
    client = log_in(office)
    (option,) = slots_on(client, lesson, WEDNESDAY)
    response = move(client, lesson, option, reason="Please", override=[need])
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID"


def test_an_allowed_override_does_not_let_a_clash_through(lesson, rohan, deepa, car, office, log_in):
    client = log_in(office)
    (option,) = slots_on(client, lesson, WEDNESDAY)
    add_lesson(rohan.person, deepa, car, at("10:00", WEDNESDAY))
    everything = ["LEARNER_AVAILABLE", "WOMAN_INSTRUCTOR", "ONE_A_DAY"]
    response = move(client, lesson, option, reason="Please", override=everything)
    assert response.status_code == 409
    assert response.json()["code"] == "SLOT_TAKEN"


def test_a_learner_cannot_override_a_need(lesson, priya, deepa, log_in):
    client = log_in(priya)
    option = client.get(f"/api/lessons/{lesson.pk}/move").json()["options"][0]
    cant_do_wednesdays(priya.person, deepa)

    offered = starts(client.get(f"/api/lessons/{lesson.pk}/move").json()["options"])
    assert at("10:00", WEDNESDAY) not in offered
    response = move(client, lesson, option, override=["LEARNER_AVAILABLE"])
    assert response.status_code == 403
    assert response.json()["code"] == "NOT_ALLOWED"


@pytest.mark.parametrize("time", ["07:00:01", "09:59:59"])
def test_after_a_school_change_the_learner_moves_or_cancels_free_past_the_cutoff(
    lesson, priya, office, log_in, clock, time
):
    moving, cancelling = lesson, add_lesson(
        priya.person,
        add_instructor("Meera", hours=("10:00", "10:45")),
        add_vehicle(name="Car 2"),
        at("10:00", WEDNESDAY + timedelta(days=7)),
        enrolment=lesson.enrolment,
    )
    school = log_in(office)
    learner = log_in(priya)
    for changed, day in ((moving, WEDNESDAY), (cancelling, WEDNESDAY + timedelta(days=1))):
        option = slots_on(school, changed, day)[0]
        assert move(school, changed, option, reason="Short of cars").status_code == 200

    clock.set(at(time, WEDNESDAY))
    upcoming = next_lesson(learner)
    assert upcoming["id"] == str(moving.pk)
    assert (upcoming["can_move"], upcoming["cancel_uses_lesson"]) == (True, False)
    option = learner.get(f"/api/lessons/{moving.pk}/move").json()["options"][0]
    assert move(learner, moving, option).status_code == 200

    clock.set(at(time, WEDNESDAY + timedelta(days=1)))
    response = cancel(learner, cancelling, expected_uses_lesson=False)
    assert response.status_code == 200, response.json()
    assert response.json()["uses_lesson"] is False
    assert learner.get("/api/learners/me/home").json()["lessons_left"] == 20


def test_a_school_changed_lesson_is_fixed_once_it_starts(lesson, priya, office, log_in, clock):
    school = log_in(office)
    (option,) = slots_on(school, lesson, WEDNESDAY)
    move(school, lesson, option, reason="Short of cars")
    clock.set(at("10:00", WEDNESDAY))
    learner = log_in(priya)
    assert move(learner, lesson, option).status_code == 422
    assert cancel(learner, lesson).status_code == 422
    assert move(school, lesson, option, reason="Too late").status_code == 422
    assert cancel(school, lesson, reason="Too late").status_code == 422


def test_the_learner_sees_what_the_school_changed(lesson, priya, office, log_in):
    learner = log_in(priya)
    before = next_lesson(learner)
    assert before["changed_from"] is None
    school = log_in(office)
    (option,) = slots_on(school, lesson, WEDNESDAY)
    move(school, lesson, option, reason="Deepa has a clinic visit")

    after = next_lesson(learner)
    assert after["changed_by_school"] is True
    assert after["starts_at"] == option["starts_at"]
    assert after["changed_from"] == {
        key: before[key] for key in ("instructor", "vehicle", "starts_at", "ends_at")
    }
    assert "clinic" not in str(after)  # The reason is the school's own record

    # Once they move it themselves, the school's change is no longer what put it there.
    move(learner, lesson, learner.get(f"/api/lessons/{lesson.pk}/move").json()["options"][0])
    assert next_lesson(learner)["changed_from"] is None
    assert next_lesson(learner)["changed_by_school"] is True


def test_office_cancels_after_the_cutoff_and_records_who_and_why(
    lesson, priya, office, log_in, clock
):
    clock.set(at("09:59"))
    response = cancel(log_in(office), lesson, reason="No car is free")

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled_by_school"
    assert response.json()["uses_lesson"] is False
    change = LessonChange.objects.get(lesson=lesson)
    assert (change.changed_by, change.reason) == (office, "No car is free")
    assert change.old_starts_at == at("10:00")
    assert change.new_starts_at is None
    learner = log_in(priya)
    assert learner.get("/api/learners/me/home").json()["lessons_left"] == 20


def test_office_can_move_or_cancel_a_drafted_lesson(lesson, office, log_in):
    type(lesson).objects.update(status="drafted")
    client = log_in(office)
    (option,) = slots_on(client, lesson, WEDNESDAY)
    response = move(client, lesson, option, reason="Short of cars")
    assert response.status_code == 200
    assert response.json()["status"] == "drafted"
    assert cancel(client, lesson, reason="No car is free").status_code == 200


def test_a_driving_test_keeps_its_time(lesson, deepa, office, log_in):
    type(lesson).objects.update(kind="test")
    Shift = deepa.shifts.model
    Shift.objects.filter(instructor=deepa).update(end_time="18:00")
    add_vehicle(name="Car 2")
    client = log_in(office)

    (option,) = slots_on(client, lesson, TUESDAY)
    assert (option["vehicle"]["name"], starts([option])) == ("Car 2", [at("10:00")])
    assert slots_on(client, lesson, WEDNESDAY) == []
    later = {**option, "starts_at": at("11:00").isoformat()}
    assert move(client, lesson, later, reason="Busy day").json()["field"] == "starts_at"
    assert move(client, lesson, option, reason="Car 1 is needed").status_code == 200


def test_approving_a_plan_leaves_alone_a_lesson_already_moved_by_hand(
    lesson, car, office, log_in, clock
):
    add_vehicle(name="Car 2")
    clock.set(at("06:15"))
    client = log_in(office)
    plan_id = client.post(f"/api/vehicles/{car.pk}/breakdown").json()["recovery_plan_id"]
    (option,) = slots_on(client, lesson, WEDNESDAY)
    assert move(client, lesson, option, reason="Priya prefers it").status_code == 200

    (item,) = client.get(f"/api/recovery-plans/{plan_id}").json()["items"]
    assert (item["is_open"], item["told"]) == (False, False)
    result = client.post(f"/api/recovery-plans/{plan_id}/approve", reviewed(client, plan_id)).json()
    assert result == {"applied": [], "stale": [], "undecided": []}
    (still,) = client.get("/api/day", {"date": WEDNESDAY}).json()["lessons"]
    assert starts([still]) == [at("10:00", WEDNESDAY)]


def test_only_office_and_its_learner_can_change_a_lesson(lesson, rohan, suresh, office, log_in):
    (option,) = slots_on(log_in(office), lesson, WEDNESDAY)
    for user in (rohan, suresh):
        client = log_in(user)
        assert move(client, lesson, option, reason="Mine").status_code == 403
        assert cancel(client, lesson, reason="Mine").status_code == 403


def test_changing_only_the_car_by_hand_also_takes_a_lesson_out_of_its_plan(
    lesson, car, office, log_in, clock
):
    add_vehicle(name="Car 2")
    add_vehicle(name="Car 3")
    clock.set(at("06:15"))
    client = log_in(office)
    plan_id = client.post(f"/api/vehicles/{car.pk}/breakdown").json()["recovery_plan_id"]
    option = next(
        o for o in slots_on(client, lesson, TUESDAY) if o["vehicle"]["name"] == "Car 3"
    )
    move(client, lesson, option, reason="Priya learnt in Car 3")

    client.post(f"/api/recovery-plans/{plan_id}/approve", reviewed(client, plan_id))
    (still,) = client.get("/api/day", {"date": TUESDAY}).json()["lessons"]
    assert still["vehicle"]["name"] == "Car 3"


def test_moving_a_lesson_out_of_an_absence_by_hand_takes_it_out_of_the_plan(
    lesson, deepa, office, log_in, clock
):
    """Even with the same instructor, at a time after their leave."""
    add_instructor("Suresh")
    clock.set(at("06:15"))
    client = log_in(office)
    leave = {"starts_at": at("00:00").isoformat(), "ends_at": at("23:00").isoformat()}
    response = client.post(f"/api/instructors/{deepa.pk}/leave", leave, format="json")
    plan_id = response.json()["recovery_plan_id"]
    option = next(
        o for o in slots_on(client, lesson, WEDNESDAY) if o["instructor"]["name"] == "Deepa"
    )
    assert move(client, lesson, option, reason="Priya wants to stay with Deepa").status_code == 200

    result = client.post(f"/api/recovery-plans/{plan_id}/approve", reviewed(client, plan_id)).json()
    assert result == {"applied": [], "stale": [], "undecided": []}
    (still,) = client.get("/api/day", {"date": WEDNESDAY}).json()["lessons"]
    assert still["instructor"]["name"] == "Deepa"
    assert all(item["kind"] != "absence" for item in client.get("/api/attention").json())


def test_after_two_school_changes_the_learner_sees_where_the_lesson_first_was(
    lesson, priya, office, log_in
):
    learner, school = log_in(priya), log_in(office)
    before = next_lesson(learner)
    for day in (WEDNESDAY, WEDNESDAY + timedelta(days=1)):
        (option,) = slots_on(school, lesson, day)
        move(school, lesson, option, reason="Short of cars")
    assert next_lesson(learner)["changed_from"]["starts_at"] == before["starts_at"]

    # Put back where it was, there is nothing to compare.
    (option,) = slots_on(school, lesson, TUESDAY)
    move(school, lesson, option, reason="A car is free again")
    assert next_lesson(learner)["changed_from"] is None


def test_a_draft_moved_with_an_override_can_still_be_accepted(
    priya, deepa, car, office, log_in, clock
):
    enrolment = enrol(priya.person)
    enrolment.included_lessons = 1
    enrolment.save()
    school, learner = log_in(office), log_in(priya)
    (draft,) = school.post(
        "/api/drafts", {"learner_ids": [priya.person_id]}, format="json"
    ).json()
    drafted = enrolment.lessons.get()
    cant_do_wednesdays(priya.person, deepa)
    (option,) = slots_on(school, drafted, WEDNESDAY)
    need = option["breaks"]
    assert need == ["LEARNER_AVAILABLE"]
    moved = move(school, drafted, option, reason="Agreed by phone", override=need)
    assert moved.status_code == 200, moved.json()
    assert moved.json()["status"] == "drafted"
    assert moved.json()["changed_from"]["starts_at"] == draft["lessons"][0]["starts_at"]

    accepted = learner.post(f"/api/learners/{priya.person_id}/draft/accept", {}, format="json")
    assert accepted.status_code == 200, accepted.json()
    assert next_lesson(learner)["starts_at"] == option["starts_at"]


def test_office_cannot_change_a_draft_that_has_lapsed(priya, deepa, car, office, log_in, clock):
    enrolment = enrol(priya.person)
    school = log_in(office)
    school.post("/api/drafts", {"learner_ids": [priya.person_id]}, format="json")
    drafted = enrolment.lessons.order_by("-starts_at").first()
    clock.advance(hours=24)
    for response in (
        school.get(f"/api/lessons/{drafted.pk}/move"), cancel(school, drafted, reason="Late")
    ):
        assert (response.status_code, response.json()["code"]) == (409, "DRAFT_LAPSED")
