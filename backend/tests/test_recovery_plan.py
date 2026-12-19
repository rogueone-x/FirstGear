"""A breakdown, reported by an instructor, builds a Recovery Plan for Office to open.

The first tests use the demo's Car 7 scene. The rest use a school just big enough for one rule.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta

import pytest
from django.db import connection

from courses.models import Enrolment
from instructors.models import Shift
from learners.models import Availability
from licensing.models import Licence, RTOTest
from scheduling.models import Lesson

from .conftest import IST
from .test_monday_snapshot import (  # noqa: F401
    client_for,
    demo_mode,
    demo_office,
    load_snapshot,
    mode,
)
from .test_slots import add_instructor, add_lesson, add_vehicle, enrol

MONDAY = date(2027, 1, 11)
ALL_DAY = ("06:00", "20:00")


def at(value, day=MONDAY):
    return datetime.combine(day, time.fromisoformat(value), IST)


def report(client, vehicle_id, status=201):
    response = client.post(f"/api/vehicles/{vehicle_id}/breakdown")
    assert response.status_code == status, response.json()
    return response.json()


def reviewed(client, plan_id):
    """What Office sends to say which review it is choosing from or approving."""
    plan = client.get(f"/api/recovery-plans/{plan_id}").json()
    return {"expected_review_revision": plan.get("review_revision", "none")}


def get_plan(office, reported):
    response = office.get(f"/api/recovery-plans/{reported['recovery_plan_id']}")
    assert response.status_code == 200, response.json()
    return response.json()


def fix(option):
    start = datetime.fromisoformat(option["starts_at"]).astimezone(IST)
    return option["vehicle"]["name"], option["instructor"]["name"], start


def chosen(item):
    return None if item["chosen"] is None else fix(item["options"][item["chosen"]])


def by_learner(plan):
    return {item["lesson"]["learner"]["name"]: item for item in plan["items"]}


# The Car 7 scene


@pytest.fixture
def scene(demo_office):  # noqa: F811
    """Office and Suresh on the demo's Monday, and Car 7's id."""
    office = load_snapshot(demo_office)
    login = office.post("/api/demo/login-as", {"email": "instructor@example.com"})
    vehicles = office.get("/api/day").json()["vehicles"]
    car_7 = next(vehicle["id"] for vehicle in vehicles if vehicle["name"] == "Car 7")
    return office, client_for(login.json()["token"]), car_7


def test_car_7_gives_the_expected_plan(scene):
    office, suresh, car_7 = scene

    reported = report(suresh, car_7)
    plan = get_plan(office, reported)

    assert reported["vehicle"] == {"id": car_7, "name": "Car 7"}
    assert reported["affected_lessons"] == 5
    assert plan["cause"] == {
        "kind": "breakdown",
        "title": "Car 7 won't start",
        "vehicle": {"id": car_7, "name": "Car 7"},
        "instructor": None,
        "leave_id": None,
        "starts_at": at("06:15").isoformat(),
        "ends_at": None,
    }
    assert plan["closed_at"] is None
    assert [(i["lesson"]["learner"]["name"], chosen(i)) for i in plan["items"]] == [
        ("Rohan", ("Car 9", "Anil", at("06:30"))),
        ("Priya", ("Car 3", "Suresh", at("07:15"))),
        ("Neha", ("Car 3", "Suresh", at("08:30"))),
        ("Arjun", None),
        ("Kavya", ("Car 3", "Meera", at("17:00"))),
    ]
    items = by_learner(plan)
    assert items["Rohan"]["options"][0]["reason"] == "The earliest time today"
    assert items["Priya"]["options"][0]["reason"] == "Same instructor, same time"
    assert all(i["decision_reason"] is None for name, i in items.items() if name != "Arjun")


def test_arjuns_driving_test_is_left_for_office_with_its_options(scene):
    office, suresh, car_7 = scene
    arjun = by_learner(get_plan(office, report(suresh, car_7)))["Arjun"]
    assert arjun["chosen"] is None
    assert arjun["decision_reason"] == (
        "Car 7 is reserved for Arjun's driving test. Changing a test-day car needs your decision."
    )
    assert len(arjun["options"]) == 3
    assert {fix(option)[1:] for option in arjun["options"]} == {("Suresh", at("11:00"))}
    assert "Car 7" not in {fix(option)[0] for option in arjun["options"]}


def test_each_lesson_keeps_up_to_3_alternatives_to_its_fix(scene):
    office, suresh, car_7 = scene
    items = by_learner(get_plan(office, report(suresh, car_7)))
    for name in ("Rohan", "Priya", "Neha", "Kavya"):
        fixes = [fix(option) for option in items[name]["options"]]
        assert len(fixes) == len(set(fixes)) == 4
    # Another time or instructor is more use to Office than the same one in yet another car.
    assert len({fix(option)[1:] for option in items["Rohan"]["options"]}) == 4


def test_reasons_compare_with_the_lesson_and_not_the_one_before(scene):
    """Anil taught Rohan's last lesson, but this one is with Suresh."""
    office, suresh, car_7 = scene
    rohan = by_learner(get_plan(office, report(suresh, car_7)))["Rohan"]
    for option in rohan["options"]:
        same = option["instructor"]["name"] == "Suresh"
        assert option["reason"].startswith("Same instructor") == same


def test_the_plan_names_who_is_waiting_now(scene):
    office, suresh, car_7 = scene
    waiting = get_plan(office, report(suresh, car_7))["waiting"]
    assert waiting["learner"]["name"] == "Rohan"
    assert waiting["phone"].startswith("+910")


def test_nothing_moves_and_nobody_is_told(scene, mailoutbox):
    office, suresh, car_7 = scene
    before = office.get("/api/day").json()["lessons"]
    plan = get_plan(office, report(suresh, car_7))
    assert office.get("/api/day").json()["lessons"] == before
    assert not any(item["told"] for item in plan["items"])
    assert mailoutbox == []


def test_reporting_twice_gives_the_same_plan(scene):
    office, suresh, car_7 = scene
    first = report(suresh, car_7)
    assert report(suresh, car_7, status=200) == first
    assert report(office, car_7, status=200) == {**first, "reported_by_you": False}
    assert [item["kind"] for item in office.get("/api/attention").json()].count("breakdown") == 1


def test_two_reports_at_once_give_one_plan(scene):
    _, suresh, car_7 = scene

    def tap(_):
        try:
            return suresh.post(f"/api/vehicles/{car_7}/breakdown")
        finally:
            connection.close()

    with ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(tap, range(2)))
    assert sorted(response.status_code for response in responses) == [200, 201]
    assert responses[0].json() == responses[1].json()


def test_office_is_led_to_the_plan_until_the_vehicle_returns(scene):
    office, suresh, car_7 = scene

    def breakdowns():
        return [i for i in office.get("/api/attention").json() if i["kind"] == "breakdown"]

    assert breakdowns() == []
    plan_id = report(suresh, car_7)["recovery_plan_id"]
    (item,) = breakdowns()
    assert item["urgency"] == "now"
    assert item["title"] == "Car 7 won't start"
    assert item["detail"] == "5 lessons affected. 4 have a proposed fix and 1 needs your decision."
    assert datetime.fromisoformat(item["due_at"]) == at("06:15")
    assert item["action"] == {
        "label": "Open Recovery Plan",
        "target": f"/office/recovery-plans/{plan_id}",
    }
    assert office.post(f"/api/vehicles/{car_7}/return").status_code == 200
    assert breakdowns() == []


# One rule at a time


@pytest.fixture
def client(office, log_in):
    return log_in(office)


@pytest.fixture
def car_7(db):
    return add_vehicle(name="Car 7")


@pytest.fixture
def instructor(db):
    return add_instructor("Suresh", hours=ALL_DAY)


@pytest.fixture
def lesson(priya, instructor, car_7):
    """Priya's lesson in Car 7 on Monday at 10:00 AM."""
    enrol(priya.person)
    return add_lesson(priya.person, instructor, car_7, at("10:00"))


@pytest.fixture
def only_item(client, car_7):
    """Report Car 7 and get the only item in its plan."""

    def _only_item():
        (item,) = get_plan(client, report(client, car_7.pk))["items"]
        return item

    return _only_item


def test_round_1_keeps_the_instructor_and_time(lesson, only_item):
    add_instructor("Anil", hours=ALL_DAY)
    add_vehicle(name="Car 3")
    item = only_item()
    assert [fix(option) for option in item["options"]] == [("Car 3", "Suresh", at("10:00"))]
    assert item["chosen"] == 0


def test_round_2_keeps_the_time(lesson, only_item, instructor):
    add_instructor("Anil", hours=ALL_DAY)
    add_vehicle(name="Car 3")
    Shift.objects.filter(instructor=instructor).update(start_time=time(12))  # Can't teach at 10:00
    item = only_item()
    assert [fix(option) for option in item["options"]] == [("Car 3", "Anil", at("10:00"))]
    assert item["options"][0]["reason"] == "Same time"


def test_round_3_is_another_time_today_close_to_the_first(lesson, only_item, rohan, instructor):
    car_3 = add_vehicle(name="Car 3")
    add_lesson(rohan.person, add_instructor("Anil", hours=("10:00", "10:45")), car_3, at("10:00"))
    item = only_item()
    assert chosen(item) == ("Car 3", "Suresh", at("09:15"))
    assert item["options"][0]["reason"] == "Same instructor, another time today"
    days = {fix(option)[2].date() for option in item["options"]}
    assert days == {MONDAY}


def test_round_4_is_another_day(lesson, only_item, priya):
    add_vehicle(name="Car 3")
    Availability.objects.create(
        person=priya.person, weekday=0, from_time=time(6), to_time=time(20), kind="cant"
    )
    item = only_item()
    assert chosen(item) == ("Car 3", "Suresh", at("10:00", MONDAY + timedelta(days=1)))
    assert item["options"][0]["reason"] == "Same instructor, another day"


def test_round_4_goes_up_to_7_days_ahead(lesson, only_item):
    add_vehicle(name="Car 3")
    Shift.objects.exclude(weekday=0).delete()
    # No licence until tomorrow leaves only the next Monday, exactly 7 days ahead.
    Licence.objects.update(issued_on=MONDAY + timedelta(days=1))
    assert chosen(only_item()) == ("Car 3", "Suresh", at("10:00", MONDAY + timedelta(days=7)))


def test_a_lesson_with_no_valid_option_says_why(lesson, only_item):
    item = only_item()  # There is no other car
    assert (item["options"], item["chosen"]) == ([], None)
    assert item["decision_reason"] == (
        "No other car, instructor or time in the next 7 days meets every Need."
    )


def test_a_driving_test_is_never_offered_another_time(lesson, only_item, instructor):
    """The RTO sets the time of a test, so the school can't move it."""
    Lesson.objects.update(kind="test")
    RTOTest.objects.create(person=lesson.person, kind="driving", test_on=MONDAY, lesson=lesson)
    add_vehicle(name="Car 3")
    Shift.objects.update(start_time=time(12))
    item = only_item()
    assert (item["options"], item["chosen"]) == ([], None)
    assert item["decision_reason"] == (
        "Car 7 is reserved for Priya's driving test, and no other car and instructor can make that time."
    )


def test_a_driving_test_under_way_leaves_office_to_decide(lesson, only_item, clock):
    """Another car and the instructor are free, but it is too late for them."""
    Lesson.objects.update(kind="test")
    add_vehicle(name="Car 3")
    clock.set(at("10:10"))
    item = only_item()
    assert (item["options"], item["chosen"]) == ([], None)
    assert item["decision_reason"].endswith("no other car and instructor can make that time.")


def test_more_urgent_learners_are_placed_first(client, priya, rohan, car_7, instructor):
    """Both lessons have to move to the only slot left today."""
    priyas = enrol(priya.person)
    Licence.objects.create(
        person=rohan.person,
        kind="learners",
        issued_on=date(2026, 12, 1),
        expires_on=date(2027, 6, 1),
    )
    rohans = Enrolment.objects.create(
        person=rohan.person, course=priyas.course, price_paise=1, included_lessons=20
    )
    RTOTest.objects.create(
        person=rohan.person, kind="driving", test_on=MONDAY + timedelta(days=12)
    )
    add_lesson(priya.person, instructor, car_7, at("08:00"), enrolment=priyas)
    add_lesson(rohan.person, instructor, car_7, at("09:00"), enrolment=rohans)
    Shift.objects.filter(instructor=instructor).delete()
    add_instructor("Anil", hours=("12:00", "12:45"))
    add_vehicle(name="Car 3")

    items = by_learner(get_plan(client, report(client, car_7.pk)))

    assert chosen(items["Rohan"]) == ("Car 3", "Anil", at("12:00"))
    assert chosen(items["Priya"]) == ("Car 3", "Anil", at("12:00", MONDAY + timedelta(days=1)))


def test_only_the_rest_of_today_in_that_vehicle_is_affected(
    client, priya, rohan, car_7, instructor, clock
):
    car_3 = add_vehicle(name="Car 3")
    tomorrow = MONDAY + timedelta(days=1)
    enrol(priya.person)
    add_lesson(rohan.person, instructor, car_7, at("08:00"))  # Over, though never marked
    under_way = add_lesson(priya.person, instructor, car_7, at("09:00"))
    add_lesson(rohan.person, instructor, car_3, at("11:00"))
    add_lesson(rohan.person, instructor, car_7, at("13:00"), status="cancelled_by_learner")
    add_lesson(priya.person, instructor, car_7, at("09:00", tomorrow))
    clock.set(at("09:10"))

    plan = get_plan(client, report(client, car_7.pk))

    assert [item["lesson"]["id"] for item in plan["items"]] == [str(under_way.pk)]


def test_a_breakdown_with_no_lessons_left_still_tells_office(client, car_7):
    reported = report(client, car_7.pk)
    assert reported["affected_lessons"] == 0
    plan = get_plan(client, reported)
    assert (plan["items"], plan["waiting"]) == ([], None)
    (item,) = [i for i in client.get("/api/attention").json() if i["kind"] == "breakdown"]
    assert item["detail"] == "No lessons affected today."


def test_the_vehicle_is_offered_to_nobody_until_office_returns_it(client, ask, lesson, car_7):
    def cars():
        tomorrow = MONDAY + timedelta(days=1)
        return {option["vehicle"]["name"] for option in ask(tomorrow)["options"]}

    assert cars() == {"Car 7"}
    reported = report(client, car_7.pk)
    assert cars() == set()
    response = client.post(f"/api/vehicles/{car_7.pk}/return")
    assert response.status_code == 200
    assert response.json() == {"id": str(car_7.pk), "name": "Car 7"}
    assert cars() == {"Car 7"}
    assert get_plan(client, reported)["closed_at"] is not None
    # It can be returned twice, and a later breakdown is a new one.
    assert client.post(f"/api/vehicles/{car_7.pk}/return").status_code == 200
    assert report(client, car_7.pk)["recovery_plan_id"] != reported["recovery_plan_id"]


def test_who_may_do_what(api, log_in, client, suresh, priya, car_7):
    learner, instructor = log_in(priya), log_in(suresh)
    breakdown, back = f"/api/vehicles/{car_7.pk}/breakdown", f"/api/vehicles/{car_7.pk}/return"
    assert api.post(breakdown).status_code == 401
    assert learner.post(breakdown).status_code == 403
    plan = f"/api/recovery-plans/{report(instructor, car_7.pk)['recovery_plan_id']}"
    for outsider in (learner, instructor):
        assert outsider.post(back).status_code == 403
        assert outsider.get(plan).status_code == 403
    for response in (
        client.post("/api/vehicles/0/breakdown"),
        client.post("/api/vehicles/0/return"),
        client.get("/api/recovery-plans/0"),
    ):
        assert response.status_code == 404
