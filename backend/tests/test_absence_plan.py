"""An instructor's leave builds a Recovery Plan for today, at the HTTP seam.

As in test_recovery_plan.py, some tests use the demo's scene and the rest a small school. What
Office does with a plan is tested in test_approve_plan.py: here, only that absences share it.
"""

from datetime import timedelta

import pytest

from licensing.models import RTOTest
from scheduling.models import Lesson, LessonChange

from .test_approve_plan import approve, choose, day_places, ids, reopen
from .test_monday_snapshot import demo_mode, demo_office, mode  # noqa: F401
from .test_recovery_plan import ALL_DAY, MONDAY, at, by_learner, chosen, fix, get_plan, report
from .test_recovery_plan import scene as car_7_scene  # noqa: F401
from .test_slots import add_instructor, add_lesson, add_vehicle, enrol

TUESDAY = MONDAY + timedelta(days=1)


def take_leave(office, instructor_id, start, end, status=201):
    """Record leave, and get the instructor back with the id of any plan."""
    response = office.post(
        f"/api/instructors/{instructor_id}/leave",
        {"starts_at": start.isoformat(), "ends_at": end.isoformat(), "reason": "Sick"},
    )
    assert response.status_code == status, response.json()
    return response.json()


def attention(office, kind):
    return [item for item in office.get("/api/attention").json() if item["kind"] == kind]


# The demo's scene


@pytest.fixture
def scene(car_7_scene):  # noqa: F811
    """Office on the demo's Monday, with the ids of Suresh and Car 7."""
    office, _, car_7 = car_7_scene
    instructors = office.get("/api/day").json()["instructors"]
    suresh = next(row["id"] for row in instructors if row["name"] == "Suresh")
    return office, suresh, car_7


def test_sureshs_leave_passes_priyas_next_lesson_to_deepa(scene):
    """As in the storyline, after Car 7's lessons have been moved."""
    office, suresh, car_7 = scene
    approve(office, get_plan(office, report(office, car_7)))

    plan = get_plan(office, take_leave(office, suresh, at("06:15"), at("00:00", TUESDAY)))

    assert plan["cause"] == {
        "kind": "absence",
        "title": "Suresh is on leave",
        "vehicle": None,
        "instructor": {"id": suresh, "name": "Suresh"},
        "leave_id": plan["cause"]["leave_id"],
        "starts_at": at("06:15").isoformat(),
        "ends_at": at("00:00", TUESDAY).isoformat(),
    }
    assert [item["lesson"]["learner"]["name"] for item in plan["items"]] == [
        "Priya", "Neha", "Arjun",
    ]
    assert chosen(by_learner(plan)["Priya"])[1:] == ("Deepa", at("09:15"))
    assert day_places(office)["Priya"][1] == "Suresh"  # Nothing moves before approval

    assert approve(office, plan) == {
        "applied": ids(plan, "Priya", "Neha"),
        "stale": [],
        "undecided": ids(plan, "Arjun"),
    }
    assert day_places(office)["Priya"][1:] == ("Deepa", at("09:15").isoformat())


def test_deepa_is_an_option_for_priya_even_before_car_7_fails(scene):
    office, suresh, _ = scene
    plan = get_plan(office, take_leave(office, suresh, at("06:15"), at("00:00", TUESDAY)))
    priya = by_learner(plan)["Priya"]
    deepa = next(
        i for i, option in enumerate(priya["options"]) if option["instructor"]["name"] == "Deepa"
    )
    plan = choose(office, plan, "Priya", deepa)
    assert ids(plan, "Priya")[0] in approve(office, plan)["applied"]
    assert day_places(office)["Priya"][1] == "Deepa"


def test_a_lesson_in_two_plans_is_fixed_once(scene):
    """Car 7 fails and Suresh is away, so most lessons are in both plans."""
    office, suresh, car_7 = scene
    breakdown = get_plan(office, report(office, car_7))
    absence = get_plan(office, take_leave(office, suresh, at("06:15"), at("00:00", TUESDAY)))
    assert "Car 7" not in {
        fix(option)[0] for item in absence["items"] for option in item["options"]
    }
    applied = approve(office, absence)["applied"]
    places = day_places(office)

    after = by_learner(reopen(office, breakdown))
    moved = [i["lesson"]["learner"]["name"] for i in absence["items"] if i["id"] in applied]
    assert moved
    for name in moved:
        assert (after[name]["is_open"], after[name]["told"]) == (False, True)
    result = approve(office, breakdown)

    assert not set(ids(breakdown, *moved)) & {*result["applied"], *result["stale"]}
    assert {name: day_places(office)[name] for name in moved} == {
        name: places[name] for name in moved
    }


# One rule at a time


@pytest.fixture
def client(office, log_in):
    return log_in(office)


@pytest.fixture
def car_1(db):
    return add_vehicle(name="Car 1")


@pytest.fixture
def suresh_teaches(db):
    return add_instructor("Suresh", hours=ALL_DAY)


@pytest.fixture
def lesson(priya, suresh_teaches, car_1):
    """Priya's lesson with Suresh in Car 1 on Monday at 10:00 AM."""
    enrol(priya.person)
    return add_lesson(priya.person, suresh_teaches, car_1, at("10:00"))


@pytest.fixture
def away(client, suresh_teaches):
    """Record Suresh's leave, for all of Monday unless told otherwise."""

    def _away(start=None, end=None):
        start, end = start or at("06:00"), end or at("00:00", TUESDAY)
        return take_leave(client, suresh_teaches.pk, start, end)

    return _away


@pytest.fixture
def only_item(client, away):
    def _only_item(*leave):
        (item,) = get_plan(client, away(*leave))["items"]
        return item

    return _only_item


def correct(client, recorded, start, end):
    """Change the instructor's only leave."""
    url = f"/api/instructors/{recorded['id']}/leave/{recorded['leave'][0]['id']}"
    response = client.put(url, {"starts_at": start.isoformat(), "ends_at": end.isoformat()})
    assert response.status_code == 200, response.json()
    return response.json()


def test_round_1_keeps_the_vehicle_and_time(lesson, only_item):
    add_instructor("Anil", hours=ALL_DAY)
    add_vehicle(name="Car 3")
    item = only_item()
    assert [fix(option) for option in item["options"]] == [("Car 1", "Anil", at("10:00"))]
    assert (item["chosen"], item["options"][0]["reason"]) == (0, "Same time")


def test_round_2_keeps_the_time(client, lesson, away, car_1):
    add_instructor("Anil", hours=ALL_DAY)
    car_3 = add_vehicle(name="Car 3")
    report(client, car_1.pk)
    (item,) = get_plan(client, away())["items"]
    assert [fix(option) for option in item["options"]] == [(car_3.name, "Anil", at("10:00"))]


def test_round_3_is_another_time_today(lesson, only_item):
    add_instructor("Anil", hours=("12:00", "12:45"))
    item = only_item()
    assert [fix(option) for option in item["options"]] == [("Car 1", "Anil", at("12:00"))]
    assert item["options"][0]["reason"] == "Another time today"


def test_round_3_can_wait_for_the_same_instructor(lesson, only_item):
    item = only_item(at("06:00"), at("12:00"))
    assert chosen(item) == ("Car 1", "Suresh", at("12:00"))
    assert item["options"][0]["reason"] == "Same instructor, another time today"


def test_round_4_is_another_day(lesson, only_item):
    assert chosen(only_item()) == ("Car 1", "Suresh", at("10:00", TUESDAY))


def test_a_lesson_with_no_valid_option_says_why(lesson, only_item):
    item = only_item(at("06:00"), at("00:00", MONDAY + timedelta(days=8)))
    assert (item["options"], item["chosen"]) == ([], None)
    assert item["decision_reason"] == (
        "No other instructor or time in the next 7 days meets every Need."
    )


def test_a_learner_who_needs_a_woman_gets_nobody_else(client, lesson, away, priya):
    """Anil is free at the same time. Deepa is free only later."""
    priya.person.woman_instructor_must = True
    priya.person.save()
    add_instructor("Anil", hours=ALL_DAY)
    add_instructor("Deepa", hours=("12:00", "13:00"), is_woman=True)

    plan = get_plan(client, away())

    (item,) = plan["items"]
    assert {fix(option)[1] for option in item["options"]} == {"Deepa"}
    approve(client, plan)
    assert day_places(client)["Priya"][1] == "Deepa"


def test_with_no_woman_free_office_decides(lesson, only_item, priya):
    priya.person.woman_instructor_must = True
    priya.person.save()
    add_instructor("Anil", hours=ALL_DAY)
    item = only_item()
    assert (item["options"], item["chosen"]) == ([], None)


def test_a_driving_test_is_left_for_office_with_its_options(lesson, only_item):
    Lesson.objects.update(kind="test")
    RTOTest.objects.create(person=lesson.person, kind="driving", test_on=MONDAY, lesson=lesson)
    add_instructor("Anil", hours=ALL_DAY)
    item = only_item()
    assert [fix(option) for option in item["options"]] == [("Car 1", "Anil", at("10:00"))]
    assert item["chosen"] is None
    assert item["decision_reason"] == (
        "Car 1 is reserved for Priya's driving test. "
        "Changing a test-day instructor needs your decision."
    )


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (at("10:45"), at("20:00")),  # Once the lesson is over
        (at("06:00"), at("10:00")),  # Until it starts
        (at("06:00", TUESDAY), at("20:00", TUESDAY)),
    ],
)
def test_leave_that_affects_no_lesson_today_is_only_recorded(client, lesson, away, start, end):
    recorded = away(start, end)
    assert len(recorded["leave"]) == 1
    assert (recorded["recovery_plan_id"], recorded["affected_lessons"]) == (None, [])
    assert attention(client, "absence") == attention(client, "absence-later") == []


def test_a_pickup_during_leave_affects_the_lesson(lesson, only_item):
    Lesson.objects.update(has_pickup=True)
    assert only_item(at("06:00"), at("10:00"))["lesson"]["id"] == str(lesson.pk)


def test_only_lessons_that_can_still_take_place_are_planned(
    client, lesson, away, rohan, suresh_teaches, car_1, clock
):
    add_lesson(rohan.person, suresh_teaches, car_1, at("08:00"))  # Over, though never marked
    add_lesson(rohan.person, suresh_teaches, car_1, at("13:00"), status="cancelled_by_learner")
    clock.set(at("10:10"))
    plan = get_plan(client, away())
    assert [item["lesson"]["id"] for item in plan["items"]] == [str(lesson.pk)]


def test_an_approved_fix_is_recorded_with_the_absence_as_its_reason(client, lesson, away):
    add_instructor("Anil", hours=ALL_DAY)
    plan = get_plan(client, away())
    assert approve(client, plan)["applied"] == ids(plan, "Priya")
    assert approve(client, plan)["applied"] == []
    change = LessonChange.objects.get(lesson=lesson)
    assert (change.old_instructor.name, change.new_instructor.name) == ("Suresh", "Anil")
    assert change.reason == "Suresh is on leave"


def test_a_fix_that_went_stale_gets_fresh_options(client, lesson, away, rohan):
    anil = add_instructor("Anil", hours=ALL_DAY)
    plan = get_plan(client, away())
    add_lesson(rohan.person, anil, add_vehicle(name="Car 3"), at("10:00"))
    assert approve(client, plan)["stale"] == ids(plan, "Priya")
    (item,) = reopen(client, plan)["items"]
    assert item["chosen"] is None
    assert item["options"]


def test_office_is_led_to_the_plan_until_every_lesson_is_fixed(client, lesson, away):
    add_instructor("Anil", hours=ALL_DAY)
    recorded = away()
    plan = get_plan(client, recorded)
    (item,) = attention(client, "absence")
    context = item.pop("context")
    assert context["subject_id"] == plan["id"]
    assert context["leave_id"] == recorded["leave"][0]["id"]
    assert item == {
        "key": f"absence:{recorded['leave'][0]['id']}",
        "kind": "absence",
        "urgency": "now",
        "title": "Suresh is on leave",
        "detail": "1 lesson affected. 1 has a proposed fix.",
        "due_at": at("10:00").isoformat(),
        "action": {
            "label": "Open Recovery Plan",
            "target": f"/office/recovery-plans/{plan['id']}",
        },
    }
    assert attention(client, "breakdown") == []
    approve(client, plan)
    assert attention(client, "absence") == []


# Later days


def test_lessons_on_later_days_of_the_leave_raise_an_attention_item(
    client, lesson, away, rohan, suresh_teaches, car_1
):
    wednesday = TUESDAY + timedelta(days=1)
    add_lesson(rohan.person, suresh_teaches, car_1, at("09:00", TUESDAY))
    add_lesson(rohan.person, suresh_teaches, car_1, at("09:00", wednesday))
    add_lesson(rohan.person, suresh_teaches, car_1, at("09:00", wednesday + timedelta(days=1)))

    recorded = away(at("06:00"), at("00:00", wednesday + timedelta(days=1)))

    assert [i["lesson"]["id"] for i in get_plan(client, recorded)["items"]] == [str(lesson.pk)]
    (item,) = attention(client, "absence-later")
    context = item.pop("context")
    assert (context["subject"], context["date"]) == ("instructor", TUESDAY.isoformat())
    assert context["leave_id"] == recorded["leave"][0]["id"]
    assert item == {
        "key": f"absence-later:{recorded['leave'][0]['id']}",
        "kind": "absence-later",
        "urgency": "soon",
        "title": "Suresh has 2 lessons booked during leave",
        "detail": "Rohan, 12 Jan 9:00 AM; Rohan, 13 Jan 9:00 AM.",
        "due_at": at("09:00", TUESDAY).isoformat(),
        "action": {"label": "Review instructor", "target": "/office/instructors"},
    }
    Lesson.objects.filter(person=rohan.person).update(status="cancelled_by_learner")
    assert attention(client, "absence-later") == []


def test_on_the_day_saving_the_leave_again_plans_its_lessons(client, away, lesson, clock):
    Lesson.objects.update(starts_at=at("10:00", TUESDAY), ends_at=at("10:45", TUESDAY))
    leave = at("06:00"), at("00:00", TUESDAY + timedelta(days=1))
    recorded = away(*leave)
    assert recorded["recovery_plan_id"] is None
    clock.set(at("06:15", TUESDAY))
    (today,) = attention(client, "absence-later")
    assert today["urgency"] == "now"
    assert today["detail"] == (
        "Priya, 12 Jan 10:00 AM. Save the leave again to plan today's lessons."
    )

    (item,) = get_plan(client, correct(client, recorded, *leave))["items"]

    assert item["lesson"]["id"] == str(lesson.pk)
    assert attention(client, "absence-later") == []
    assert len(attention(client, "absence")) == 1


# Correcting leave


def test_leave_that_ends_early_closes_the_plan_and_the_lesson_goes_ahead(client, lesson, away):
    recorded = away()
    plan = get_plan(client, recorded)
    corrected = correct(client, recorded, at("06:00"), at("09:00"))
    assert corrected["recovery_plan_id"] is None
    after = reopen(client, plan)
    assert after["closed_at"] is not None
    assert after["items"] == []
    assert attention(client, "absence") == []
    # It can affect the lesson again, in the same plan.
    again = get_plan(client, correct(client, recorded, at("06:00"), at("20:00")))
    assert (again["id"], again["closed_at"], len(again["items"])) == (plan["id"], None, 1)


def test_longer_leave_adds_lessons_and_keeps_what_office_chose(
    client, lesson, away, rohan, suresh_teaches, car_1
):
    add_lesson(
        rohan.person, suresh_teaches, car_1, at("15:00"), enrolment=enrol(rohan.person, "rohans")
    )
    for name in ("Anil", "Farhan"):
        add_instructor(name, hours=ALL_DAY)
    recorded = away(at("06:00"), at("12:00"))
    choose(client, get_plan(client, recorded), "Priya", 1)

    plan = get_plan(client, correct(client, recorded, at("06:00"), at("20:00")))

    items = by_learner(plan)
    assert chosen(items["Priya"]) == ("Car 1", "Farhan", at("10:00"))
    assert chosen(items["Rohan"]) == ("Car 1", "Anil", at("15:00"))


def test_longer_leave_can_reach_a_lesson_already_moved(client, lesson, away):
    recorded = away(at("06:00"), at("12:00"))
    plan = get_plan(client, recorded)
    approve(client, plan)
    assert day_places(client)["Priya"] == ("Car 1", "Suresh", at("12:00").isoformat())

    (item,) = get_plan(client, correct(client, recorded, at("06:00"), at("14:00")))["items"]

    assert (item["told"], item["is_open"]) == (False, True)
    assert chosen(item) == ("Car 1", "Suresh", at("14:00"))


def test_a_lesson_missed_on_an_earlier_day_stays_for_office_but_is_not_planned_again(
    client, lesson, away, rohan, suresh_teaches, car_1, clock
):
    add_instructor("Anil", hours=ALL_DAY)
    leave = at("06:00"), at("00:00", TUESDAY + timedelta(days=1))
    recorded = away(*leave)
    missed = get_plan(client, recorded)["items"][0]
    clock.set(at("09:10", TUESDAY))
    # Nothing is affected today, but Office still has to deal with Priya's lesson.
    assert correct(client, recorded, *leave)["recovery_plan_id"] is None
    assert len(attention(client, "absence")) == 1

    enrol(rohan.person, "rohans")
    add_lesson(rohan.person, suresh_teaches, car_1, at("09:00", TUESDAY))
    plan = get_plan(client, correct(client, recorded, *leave))

    assert by_learner(plan)["Priya"] == missed
    assert plan["waiting"]["learner"]["name"] == "Rohan"


def test_lessons_added_by_a_correction_are_listed_in_time_order(
    client, lesson, away, rohan, suresh_teaches, car_1, clock
):
    enrol(rohan.person, "rohans")
    add_lesson(rohan.person, suresh_teaches, car_1, at("08:30"))
    recorded = away(at("10:00"), at("20:00"))
    plan = get_plan(client, correct(client, recorded, at("08:00"), at("20:00")))
    assert [item["lesson"]["learner"]["name"] for item in plan["items"]] == ["Rohan", "Priya"]
    clock.set(at("08:40"))
    assert reopen(client, plan)["waiting"]["learner"]["name"] == "Rohan"


def test_shorter_leave_can_give_a_fix_to_a_lesson_that_had_none(client, lesson, away):
    recorded = away(at("06:00"), at("00:00", MONDAY + timedelta(days=8)))
    assert chosen(get_plan(client, recorded)["items"][0]) is None
    plan = get_plan(client, correct(client, recorded, at("06:00"), at("00:00", TUESDAY)))
    assert chosen(plan["items"][0]) == ("Car 1", "Suresh", at("10:00", TUESDAY))


def test_only_office_may_record_leave_or_open_the_plan(client, lesson, away, log_in, priya, suresh):
    recorded = away()
    leave = f"/api/instructors/{recorded['id']}/leave"
    body = {"starts_at": at("06:00").isoformat(), "ends_at": at("20:00").isoformat()}
    for outsider in (log_in(priya), log_in(suresh)):
        assert outsider.post(leave, body).status_code == 403
        plan = f"/api/recovery-plans/{recorded['recovery_plan_id']}"
        assert outsider.get(plan).status_code == 403
    assert client.post("/api/instructors/0/leave", body).status_code == 404
    assert client.put(f"{leave}/0", body).status_code == 404
