"""Course drafts through the learner and Office API, with the school clock and PostgreSQL."""

from datetime import date, datetime, timedelta

from django.core.management import call_command

from licensing.models import RTOTest

from .test_booking import free_times, selection
from .test_slots import TUESDAY, add_instructor, add_vehicle, at, enrol, starts


def path(learner):
    return f"/api/learners/{learner.person_id}"


def course(learner, count, *, has_licence=False, **options):
    enrolment = enrol(learner.person, **options)
    enrolment.included_lessons = count
    enrolment.save(update_fields=["included_lessons"])
    if not has_licence:
        learner.person.licences.all().delete()
    return enrolment


def record(client, learner, **options):
    result = client.post(f"{path(learner)}/licences", {
        "number": "KL-123", "issued_on": "2027-01-11", **options,
    })
    assert result.status_code in (200, 201), result.json()


def draft(client, learner):
    response = client.get(f"{path(learner)}/draft")
    assert response.status_code == 200, response.json()
    return response.json()


def accept(client, learner, scheduled):
    return client.post(f"{path(learner)}/draft/accept", {"draft_id": scheduled["id"]})


def batch(client, *learners):
    response = client.post(
        "/api/drafts", {"learner_ids": [learner.person_id for learner in learners]}, format="json"
    )
    assert response.status_code == 200, response.json()
    return response.json()


def test_licence_recording_spreads_the_unreserved_lessons(office, priya, log_in, clock, mailoutbox):
    add_vehicle()
    add_instructor()
    course(priya, 4, has_licence=True)
    learner, school = log_in(priya), log_in(office)
    already_booked = learner.post(
        "/api/lessons", selection(priya, free_times(learner, priya)[0]), format="json"
    )
    assert already_booked.status_code == 201
    record(school, priya)

    scheduled = draft(learner, priya)
    assert scheduled["status"] == "ready"
    assert scheduled["still_to_schedule"] == 0
    assert starts(scheduled["lessons"]) == [
        at("10:00", day) for day in (date(2027, 1, 13), date(2027, 1, 27), date(2027, 2, 9))
    ]
    assert datetime.fromisoformat(scheduled["expires_at"]) == clock.now() + timedelta(hours=24)
    assert learner.get("/api/learners/me/home").json()["drafted_lessons"] == 3
    assert learner.get(f"{path(priya)}/lessons").json()["upcoming"] == [already_booked.json()]
    record(school, priya, number="KL-124")
    assert draft(learner, priya) == scheduled
    assert mailoutbox == []


def test_change_one_draft_then_accept_all(priya, rohan, office, log_in):
    add_vehicle()
    add_instructor(hours=("10:00", "11:00"))
    course(priya, 2)
    learner = log_in(priya)
    record(log_in(office), priya)
    scheduled = draft(learner, priya)
    first, second = scheduled["lessons"]
    query = {"learner_id": priya.person_id, "from": TUESDAY, "to": TUESDAY, "replacing": first["id"]}
    options = learner.get("/api/slots", query).json()["options"]
    alternative = next(option for option in options if option["starts_at"] != first["starts_at"])
    body = selection(priya, alternative)
    url = f"/api/lessons/{first['id']}/move"
    assert log_in(rohan).post(url, body).status_code == 403
    moved = learner.post(url, body)
    assert moved.status_code == 200, moved.json()
    assert moved.json()["id"] == first["id"]
    assert moved.json()["status"] == "drafted"
    assert draft(learner, priya)["lessons"] == [moved.json(), second]
    confirmed = accept(learner, priya, scheduled)
    assert confirmed.status_code == 200, confirmed.json()
    assert confirmed.json()["status"] == "accepted"
    assert accept(learner, priya, scheduled).json() == confirmed.json()
    upcoming = learner.get(f"{path(priya)}/lessons").json()["upcoming"]
    assert [lesson["id"] for lesson in upcoming] == [first["id"], second["id"]]
    assert [lesson["starts_at"] for lesson in upcoming] == [alternative["starts_at"], second["starts_at"]]
    assert all(lesson["status"] == "confirmed" for lesson in upcoming)
    assert learner.post(url, body).status_code == 422


def test_accept_rechecks_needs_and_does_not_confirm_a_partial_draft(priya, office, log_in):
    add_vehicle()
    instructor = add_instructor()
    course(priya, 2)
    record(log_in(office), priya)
    learner = log_in(priya)
    scheduled = draft(learner, priya)
    instructor.shifts.filter(weekday=TUESDAY.weekday()).delete()

    response = accept(learner, priya, scheduled)
    assert response.status_code == 409
    assert response.json()["code"] == "SLOT_TAKEN"
    assert draft(learner, priya)["lessons"] == scheduled["lessons"]
    assert learner.get(f"{path(priya)}/lessons").json()["upcoming"] == []


def test_slots_release_at_24_hours_and_office_can_redraft(priya, rohan, office, log_in, clock):
    add_vehicle()
    add_instructor()
    course(priya, 1)
    course(rohan, 1, has_licence=True, code="car-licence")
    learner, other, school = log_in(priya), log_in(rohan), log_in(office)
    record(school, priya)
    scheduled = draft(learner, priya)
    assert not free_times(other, rohan)
    clock.advance(hours=24, microseconds=-1)
    assert draft(learner, priya)["status"] == "ready"
    assert not free_times(other, rohan)
    clock.advance(microseconds=1)
    assert draft(learner, priya)["status"] == "lapsed"
    assert draft(learner, priya)["still_to_schedule"] == 1
    response = accept(learner, priya, scheduled)
    assert (response.status_code, response.json()["code"]) == (409, "DRAFT_LAPSED")
    (option,) = free_times(other, rohan)
    assert other.post("/api/lessons", selection(rohan, option), format="json").status_code == 201
    (fresh,) = batch(school, priya)
    assert fresh["id"] != scheduled["id"]
    assert fresh["status"] == "ready"
    assert len(fresh["lessons"]) == 1
    assert accept(learner, priya, scheduled).json()["code"] == "DRAFT_LAPSED"


def test_expiry_worker_preserves_the_lapsed_draft_response(priya, office, log_in, clock, capsys):
    add_vehicle()
    add_instructor()
    course(priya, 1)
    school = log_in(office)
    record(school, priya)
    scheduled = draft(school, priya)
    clock.advance(hours=24)
    call_command("lapse_drafts")
    assert "Released 1 expired draft lesson(s)." in capsys.readouterr().out
    assert accept(school, priya, scheduled).json()["code"] == "DRAFT_LAPSED"


def test_batch_drafts_in_priority_order_and_reports_unplaced_lessons(priya, rohan, office, log_in):
    vehicle = add_vehicle()
    vehicle.due_dates.filter(kind="insurance").update(due_on=TUESDAY)
    add_instructor()
    course(priya, 1, has_licence=True)
    course(rohan, 1, has_licence=True, code="car-licence")
    RTOTest.objects.create(person=priya.person, kind="driving", test_on=date(2027, 1, 15))
    RTOTest.objects.create(person=rohan.person, kind="driving", test_on=date(2027, 1, 14))
    learner, school = log_in(priya), log_in(office)
    assert learner.post("/api/drafts", {"learner_ids": [priya.person_id]}, format="json").status_code == 403
    lower, higher = batch(school, priya, rohan)
    assert lower["lessons"] == []
    assert lower["still_to_schedule"] == 1
    assert starts(higher["lessons"]) == [at("10:00")]
    assert higher["still_to_schedule"] == 0
    assert draft(learner, priya) == lower
    assert learner.get(f"{path(rohan)}/draft").status_code == 403
    assert accept(learner, rohan, higher).status_code == 403


def test_licence_gate_explains_why_road_lessons_are_closed_and_what_to_do_next(
    priya, office, log_in
):
    course(priya, 1)
    learner = log_in(priya)
    detail = draft(learner, priya)
    assert detail["status"] == "none"
    assert "records your Learner's Licence" in detail["road_lesson_notice"]
    assert "Prepare for your learner's licence test" in detail["road_lesson_notice"]
    assert learner.get("/api/learners/me/home").json()["road_lesson_notice"] == detail["road_lesson_notice"]
    record(log_in(office), priya)
    assert draft(learner, priya)["road_lesson_notice"] is None


def test_moves_and_initial_drafts_keep_the_full_review_window_even_with_pickup(
    priya, office, log_in, clock
):
    add_vehicle()
    add_instructor(hours=("09:45", "10:45"))
    course(priya, 3)
    priya.person.pickup_address = "12 Palm Lane"
    priya.person.save(update_fields=["pickup_address"])
    clock.set(at("10:00", day=TUESDAY - timedelta(days=1)))
    RTOTest.objects.create(person=priya.person, kind="driving", test_on=date(2027, 1, 13))
    record(log_in(office), priya)
    learner = log_in(priya)
    scheduled = draft(learner, priya)
    assert all(start - timedelta(minutes=15) >= clock.now() + timedelta(hours=24)
               for start in starts(scheduled["lessons"]))
    assert all(start.date() > date(2027, 1, 13) for start in starts(scheduled["lessons"]))
    lesson = scheduled["lessons"][0]
    options = learner.get("/api/slots", {
        "learner_id": priya.person_id, "from": TUESDAY, "to": TUESDAY, "replacing": lesson["id"],
    }).json()["options"]
    assert options == []
    denied = learner.post(f"/api/lessons/{lesson['id']}/move", {
        **selection(priya, lesson), "starts_at": at("10:00").isoformat(),
    })
    assert (denied.status_code, denied.json()["code"]) == (409, "SLOT_TAKEN")
    assert draft(learner, priya)["lessons"] == scheduled["lessons"]
