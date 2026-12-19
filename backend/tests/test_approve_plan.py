"""Office adjusts a Recovery Plan and approves it, at the HTTP seam.

As in test_recovery_plan.py, some tests use the demo's Car 7 scene and the rest a small school.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from django.db import connection

from automation.models import RecoveryPlan
from fleet.models import Vehicle
from instructors.models import Instructor
from learners.models import Person
from scheduling.models import Lesson, LessonChange

from .test_monday_snapshot import client_for, demo_mode, demo_office, mode  # noqa: F401
from .test_recovery_plan import (
    ALL_DAY,
    MONDAY,
    at,
    by_learner,
    chosen,
    fix,
    get_plan,
    report,
    reviewed,
)
from .test_recovery_plan import scene as car_7_scene  # noqa: F401
from .test_slots import add_instructor, add_lesson, add_vehicle, enrol


@pytest.fixture
def scene(car_7_scene):  # noqa: F811
    """Office, Car 7's id and its Recovery Plan, on the demo's Monday."""
    office, suresh, car_7 = car_7_scene
    return office, car_7, get_plan(office, report(suresh, car_7))


def choose(office, plan, name, option, status=200):
    """Pick one of a learner's options, and get the whole plan back."""
    (item,) = ids(plan, name)
    response = office.put(
        f"/api/recovery-plans/{plan['id']}/items/{item}", {"chosen": option, **reviewed(office, plan["id"])}, format="json"
    )
    assert response.status_code == status, response.json()
    return response.json()


def approve(office, plan, status=200):
    url = f"/api/recovery-plans/{plan['id']}/approve"
    response = office.post(url, reviewed(office, plan["id"]))
    assert response.status_code == status, response.json()
    return response.json()


def reopen(office, plan):
    return get_plan(office, {"recovery_plan_id": plan["id"]})


def ids(plan, *names):
    """The ids of these learners' items, in the order of the plan."""
    return [i["id"] for i in plan["items"] if i["lesson"]["learner"]["name"] in names]


def place(lesson):
    """Where and when a lesson is: its vehicle, instructor and start."""
    return lesson["vehicle"]["name"], lesson["instructor"]["name"], lesson["starts_at"]


def day_places(office):
    """Where each learner on today's board is."""
    return {x["learner"]["name"]: place(x) for x in office.get("/api/day").json()["lessons"]}


def test_approving_moves_every_lesson_with_a_fix(scene):
    office, _, plan = scene
    before = day_places(office)

    assert approve(office, plan) == {
        "applied": ids(plan, "Rohan", "Priya", "Neha", "Kavya"),
        "stale": [],
        "undecided": ids(plan, "Arjun"),
    }

    after = day_places(office)
    assert {name: after[name] for name in after if after[name] != before[name]} == {
        "Rohan": ("Car 9", "Anil", at("06:30").isoformat()),
        "Priya": ("Car 3", "Suresh", at("07:15").isoformat()),
        "Neha": ("Car 3", "Suresh", at("08:30").isoformat()),
        "Kavya": ("Car 3", "Meera", at("17:00").isoformat()),
    }
    items = by_learner(reopen(office, plan))
    assert [name for name, item in items.items() if item["told"]] == [
        "Rohan", "Priya", "Neha", "Kavya",
    ]


def test_approval_sends_one_message_only_to_affected_learners(scene, mailoutbox):
    office, _, plan = scene

    def learner(email):
        token = office.post("/api/demo/login-as", {"email": email}).json()["token"]
        return client_for(token)

    priya = learner("learner@example.com")
    arjun = learner("arjun@example.invalid")
    home = "/api/learners/me/home"
    assert priya.get(home).json()["banners"] == []
    assert mailoutbox == []
    approve(office, plan)
    assert sorted(email.to[0] for email in mailoutbox) == [
        "kavya@example.invalid", "neha@example.invalid", "priya@example.invalid",
        "rohan@example.invalid",
    ]
    (banner,) = priya.get(home).json()["banners"]
    assert banner["lesson_id"] == by_learner(plan)["Priya"]["lesson"]["id"]
    assert "Before:" in banner["text"] and "Car 7" in banner["text"]
    assert "Now:" in banner["text"] and "Car 3" in banner["text"]
    assert banner["text"] in next(email.body for email in mailoutbox if email.to == ["priya@example.invalid"])
    assert arjun.get(home).json()["banners"] == []
    seen = f"/api/messages/{banner['id']}/seen"
    assert arjun.post(seen).status_code == 404
    assert priya.post(seen).status_code == 204
    assert priya.post(seen).status_code == 204
    approve(office, plan)
    assert priya.get(home).json()["banners"] == []
    assert len(mailoutbox) == 4


def test_failed_email_still_moves_lesson_and_office_can_call(scene, monkeypatch):
    office, _, plan = scene

    def deliver(*, recipient, subject, body):
        return recipient != "priya@example.invalid"

    monkeypatch.setattr("notifications.services.send_email", deliver)
    assert approve(office, plan)["applied"] == ids(plan, "Rohan", "Priya", "Neha", "Kavya")
    assert day_places(office)["Priya"][0] == "Car 3"
    (missed,) = reopen(office, plan)["unreached"]
    assert missed["learner"]["name"] == "Priya"
    assert missed["phone"] == Person.objects.get(name="Priya").phone
    token = office.post("/api/demo/login-as", {"email": "learner@example.com"}).json()["token"]
    assert client_for(token).get("/api/learners/me/home").json()["banners"]


def test_a_fix_that_went_stale_gets_fresh_options_and_the_rest_go_through(scene):
    office, _, plan = scene
    before = day_places(office)
    cars = {vehicle["name"]: vehicle["id"] for vehicle in office.get("/api/day").json()["vehicles"]}
    report(office, cars["Car 3"])  # Priya's, Neha's and Kavya's fixes are all in it

    assert approve(office, plan) == {
        "applied": ids(plan, "Rohan"),
        "stale": ids(plan, "Priya", "Neha", "Kavya"),
        "undecided": ids(plan, "Arjun"),
    }

    after = day_places(office)
    assert {name for name in after if after[name] != before[name]} == {"Rohan"}
    items = by_learner(reopen(office, plan))
    for name in ("Priya", "Neha", "Kavya"):
        item = items[name]
        assert item["chosen"] is None
        assert item["decision_reason"] == "The options have changed, so this needs your decision."
        assert item["options"]
    for item in (items["Priya"], items["Neha"], items["Kavya"], items["Arjun"]):
        assert "Car 3" not in {fix(option)[0] for option in item["options"]}
    # Office never saw the new options, so a second tap must not apply them.
    again = approve(office, plan)
    assert (again["applied"], again["stale"]) == ([], [])
    assert again["undecided"] == ids(plan, "Priya", "Neha", "Arjun", "Kavya")


def test_a_fix_goes_stale_once_it_is_too_late_to_set_off(scene):
    office, _, plan = scene
    office.post("/api/demo/clock", {"now": at("06:20").isoformat()}, format="json")

    assert approve(office, plan)["stale"] == ids(plan, "Rohan")
    rohan = by_learner(reopen(office, plan))["Rohan"]
    assert fix(rohan["options"][0])[2] == at("06:45")


def test_approving_twice_is_harmless(scene):
    office, _, plan = scene
    approve(office, plan)
    once = reopen(office, plan), office.get("/api/day").json()["lessons"]

    assert approve(office, plan) == {"applied": [], "stale": [], "undecided": ids(plan, "Arjun")}

    assert (reopen(office, plan), office.get("/api/day").json()["lessons"]) == once
    assert LessonChange.objects.count() == 4


def test_two_approvals_at_once_apply_each_fix_once(scene):
    office, _, plan = scene

    def tap(_):
        try:
            return office.post(
                f"/api/recovery-plans/{plan['id']}/approve",
                {"expected_review_revision": plan["review_revision"]},
            )
        finally:
            connection.close()

    with ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(tap, range(2)))
    # The second one finds that the first has moved the lessons that it reviewed.
    assert sorted(response.status_code for response in responses) == [200, 409]
    (applied,) = [r.json()["applied"] for r in responses if r.status_code == 200]
    assert len(applied) == 4
    assert LessonChange.objects.count() == 4


def test_a_moved_lesson_is_marked_and_recorded(scene):
    office, _, plan = scene
    priyas = by_learner(plan)["Priya"]["lesson"]
    approve(office, plan)

    schedule = office.get(f"/api/learners/{priyas['learner']['id']}/lessons").json()
    marks = {lesson["id"]: lesson["changed_by_school"] for lesson in schedule["upcoming"]}
    assert [id for id, marked in marks.items() if marked] == [priyas["id"]]
    # No screen shows the record yet.
    change = LessonChange.objects.get(lesson=priyas["id"])
    assert (change.old_vehicle.name, change.new_vehicle.name) == ("Car 7", "Car 3")
    assert change.old_instructor == change.new_instructor
    assert change.old_starts_at == change.new_starts_at == at("07:15")
    assert change.changed_by.email == "office@example.com"
    assert change.reason == "Car 7 won't start"


# One rule at a time


@pytest.fixture
def client(office, log_in):
    return log_in(office)


@pytest.fixture
def swap(client, priya, rohan, monkeypatch):
    """A plan in which Priya and Rohan, both at 10:00 AM, take each other's cars.

    Written by hand, because a breakdown's own fixes never use another lesson's old slot.
    """
    broken = report(client, add_vehicle(name="Car 7").pk)
    plan = RecoveryPlan.objects.get(pk=broken["recovery_plan_id"])
    # As if both lessons had lost their cars. Otherwise they count as already moved out of Car 7.
    monkeypatch.setattr(RecoveryPlan, "affects", lambda plan, lesson: True)
    car_1, car_2 = add_vehicle(name="Car 1"), add_vehicle(name="Car 2")
    anil, deepa = add_instructor("Anil", hours=ALL_DAY), add_instructor("Deepa", hours=ALL_DAY)
    for learner, code, instructor, old, new in (
        (priya, "a", anil, car_1, car_2),
        (rohan, "b", deepa, car_2, car_1),
    ):
        enrolment = enrol(learner.person, code)
        lesson = add_lesson(learner.person, instructor, old, at("10:00"), enrolment=enrolment)
        option = {
            "instructor": {"id": str(instructor.pk), "name": instructor.name},
            "vehicle": {"id": str(new.pk), "name": new.name},
            "starts_at": at("10:00").isoformat(),
            "ends_at": at("10:45").isoformat(),
            "reason": "Same instructor, same time",
        }
        plan.items.create(lesson=lesson, options=[option], chosen=0)
    return get_plan(client, {"recovery_plan_id": plan.pk})


@pytest.mark.django_db(transaction=True)  # Overlaps are only refused on commit
def test_two_lessons_can_swap_vehicles(client, swap):
    assert approve(client, swap)["applied"] == ids(swap, "Priya", "Rohan")
    places = day_places(client)
    assert (places["Priya"][0], places["Rohan"][0]) == ("Car 2", "Car 1")


@pytest.mark.django_db(transaction=True)
def test_half_a_swap_is_not_applied(client, swap, rohan):
    """Rohan can no longer move, so Priya can't have his car either."""
    rohan.person.licences.all().delete()
    result = approve(client, swap)
    assert (result["applied"], result["stale"]) == ([], ids(swap, "Priya", "Rohan"))
    places = day_places(client)
    assert (places["Priya"][0], places["Rohan"][0]) == ("Car 1", "Car 2")


def test_a_lesson_cancelled_since_is_left_alone(scene):
    office, _, plan = scene
    rohans = Lesson.objects.filter(pk=by_learner(plan)["Rohan"]["lesson"]["id"])
    rohans.update(status="cancelled_by_learner")

    assert approve(office, plan) == {
        "applied": ids(plan, "Priya", "Neha", "Kavya"),
        "stale": [],
        "undecided": ids(plan, "Arjun"),
    }
    assert rohans.get().starts_at == at("06:15")
    after = reopen(office, plan)
    assert after["waiting"] is None
    assert [name for name, item in by_learner(after).items() if item["is_open"]] == ["Arjun"]


def test_a_closed_plan_cannot_be_approved(scene):
    office, car_7, plan = scene
    before = day_places(office)
    office.post(f"/api/vehicles/{car_7}/return")
    assert approve(office, plan, status=422)["code"] == "INVALID"
    assert day_places(office) == before


def test_attention_counts_what_is_left(scene):
    office, _, plan = scene
    approve(office, plan)
    (item,) = [i for i in office.get("/api/attention").json() if i["kind"] == "breakdown"]
    assert item["detail"] == "5 lessons affected. 4 moved and 1 needs your decision."
    assert item["due_at"] == at("11:00").isoformat()


def test_arjuns_lesson_can_be_decided_and_approved_afterwards(scene):
    office, _, plan = scene
    approve(office, plan)

    arjun = by_learner(choose(office, plan, "Arjun", 1))["Arjun"]
    assert (arjun["chosen"], arjun["decision_reason"], arjun["told"]) == (1, None, False)
    assert day_places(office)["Arjun"][0] == "Car 7"  # Nothing moves before approval

    assert approve(office, plan) == {"applied": ids(plan, "Arjun"), "stale": [], "undecided": []}
    assert day_places(office)["Arjun"] == (*chosen(arjun)[:2], at("11:00").isoformat())


def test_choosing_moves_nothing_and_leaves_fixes_that_still_hold(scene, mailoutbox):
    office, _, plan = scene
    before = day_places(office)

    changed = by_learner(choose(office, plan, "Priya", 1))

    assert changed["Priya"]["chosen"] == 1
    for name in ("Rohan", "Neha", "Arjun", "Kavya"):
        assert changed[name] == by_learner(plan)[name]
    assert day_places(office) == before
    assert mailoutbox == []


@pytest.fixture
def contest(client, priya, rohan):
    """Rohan and Priya both have to move, and one car and instructor are left, 12:00 to 1:30 PM.

    Rohan, the more urgent, is placed first.
    """
    car_7, suresh = add_vehicle(name="Car 7"), add_instructor("Suresh", hours=("08:00", "09:45"))
    for learner, start, lessons in ((priya, "08:00", 10), (rohan, "09:00", 20)):
        enrolment = enrol(learner.person, learner.email)
        enrolment.included_lessons = lessons
        enrolment.save()
        add_lesson(learner.person, suresh, car_7, at(start), enrolment=enrolment)
    suresh.shifts.all().delete()
    add_instructor("Anil", hours=("12:00", "13:30"))
    add_vehicle(name="Car 3")
    plan = get_plan(client, report(client, car_7.pk))
    items = by_learner(plan)
    assert [fix(option)[2] for option in items["Rohan"]["options"]] == [
        at("12:00"), at("12:15"), at("12:30"), at("12:45"),
    ]
    assert chosen(items["Priya"])[2] == at("12:45")
    return plan


def test_another_choice_gives_a_displaced_lesson_a_new_fix(client, contest):
    plan = choose(client, contest, "Rohan", 3)

    items = by_learner(plan)
    assert chosen(items["Rohan"]) == ("Car 3", "Anil", at("12:45"))
    assert chosen(items["Priya"]) == ("Car 3", "Anil", at("12:00"))
    assert approve(client, plan)["applied"] == ids(plan, "Priya", "Rohan")
    assert day_places(client)["Priya"] == ("Car 3", "Anil", at("12:00").isoformat())


def test_a_displaced_lesson_may_have_to_move_to_another_day(client, contest):
    items = by_learner(choose(client, contest, "Rohan", 1))  # Too little is left on either side
    assert chosen(items["Priya"])[2] == at("12:00", MONDAY + timedelta(days=1))


def test_an_undecided_lesson_is_offered_only_what_is_left(client, contest):
    Lesson.objects.filter(person__name="Priya").update(kind="test")
    Lesson.objects.filter(person__name="Priya").update(
        starts_at=at("12:45"), ends_at=at("13:30")
    )
    plan = choose(client, contest, "Rohan", 3)
    priya = by_learner(plan)["Priya"]
    assert (priya["chosen"], priya["options"]) == (None, [])
    assert "no other car and instructor can make that time" in priya["decision_reason"]
    plan = choose(client, plan, "Rohan", 0)
    priya = by_learner(plan)["Priya"]
    assert priya["chosen"] is None
    assert [fix(option)[2] for option in priya["options"]] == [at("12:45")]


def test_an_option_that_has_gone_comes_back_with_new_ones(client, contest, priya):
    """Someone else took it after the plan was built."""
    other = Person.objects.create(name="Neha", phone="+919800000099")
    anil, car_3 = Instructor.objects.get(name="Anil"), Vehicle.objects.get(name="Car 3")
    add_lesson(other, anil, car_3, at("12:45"))

    plan = choose(client, contest, "Rohan", 3)

    rohan = by_learner(plan)["Rohan"]
    assert rohan["chosen"] is None
    assert rohan["decision_reason"] == "The options have changed, so this needs your decision."
    assert at("12:45") not in {fix(option)[2] for option in rohan["options"]}
    assert rohan["options"]


def test_what_cannot_be_chosen(scene):
    office, car_7, plan = scene
    for option in (4, -1, None, "best"):
        refusal = choose(office, plan, "Rohan", option, status=422)
        assert (refusal["code"], refusal["field"]) == ("INVALID", "chosen")
    assert reopen(office, plan) == plan
    approve(office, plan)
    assert choose(office, plan, "Rohan", 1, status=422)["code"] == "INVALID"
    office.post(f"/api/vehicles/{car_7}/return")
    assert choose(office, plan, "Arjun", 1, status=422)["message"] == "This plan is closed."


def test_only_office_may_choose_and_approve(api, client, log_in, priya, suresh):
    plan = f"/api/recovery-plans/{report(client, add_vehicle().pk)['recovery_plan_id']}"
    for path, method in ((f"{plan}/items/1", "put"), (f"{plan}/approve", "post")):
        assert getattr(api, method)(path).status_code == 401
        for outsider in (log_in(priya), log_in(suresh)):
            assert getattr(outsider, method)(path).status_code == 403
    assert client.post("/api/recovery-plans/0/approve", reviewed(client, 0)).status_code == 404
    for path in (f"{plan}/items/0", "/api/recovery-plans/0/items/1"):
        assert client.put(path, {"chosen": 0, **reviewed(client, 0)}, format="json").status_code == 404


def test_the_demo_can_be_loaded_again_after_approving(scene):
    office, _, plan = scene
    approve(office, plan)
    assert office.post("/api/demo/load", {"snapshot": "monday"}).status_code == 200
    assert LessonChange.objects.count() == 0


def test_undecided_lessons_do_not_hide_options_from_each_other(client, contest):
    """Nothing is taken until it is chosen, so Office may give the last slot to either."""
    Lesson.objects.filter(person__name="Priya").update(
        kind="test", starts_at=at("12:00"), ends_at=at("12:45")
    )
    other = Person.objects.create(name="Neha", phone="+919800000099")
    anil, car_3 = Instructor.objects.get(name="Anil"), Vehicle.objects.get(name="Car 3")
    add_lesson(other, anil, car_3, at("12:45"))

    items = by_learner(choose(client, contest, "Rohan", 3))  # Just taken by Neha

    assert (items["Rohan"]["chosen"], items["Priya"]["chosen"]) == (None, None)
    for name in ("Rohan", "Priya"):
        assert fix(items[name]["options"][0]) == ("Car 3", "Anil", at("12:00"))
