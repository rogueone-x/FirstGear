"""Which free times come first, and why: GET /api/slots.

Deepa and Car 1 can teach Priya at any time of day unless a test narrows it.
"""

from datetime import date, time, timedelta

import pytest

from instructors.models import Shift
from learners.models import Availability, Person
from licensing.models import Licence, RTOTest

from .conftest import TUESDAY
from .test_slots import (
    add_instructor,
    add_lesson,
    add_vehicle,
    at,
    enrol,
    starts,
)

YESTERDAY = TUESDAY - timedelta(days=2)  # The fake clock starts on Monday


@pytest.fixture
def car(db):
    return add_vehicle()


@pytest.fixture
def deepa(db):
    return add_instructor(hours=("06:00", "20:00"))


@pytest.fixture
def enrolment(priya):
    return enrol(priya.person)


@pytest.fixture
def school(car, deepa, enrolment):
    """One instructor and one car, free all day."""


def prefers(person, start, end, weekday=1):
    Availability.objects.create(
        person=person,
        weekday=weekday,
        from_time=time.fromisoformat(start),
        to_time=time.fromisoformat(end),
        kind="prefer",
    )


def named(option):
    return option["instructor"]["name"], option["vehicle"]["name"]


def test_a_preferred_time_comes_first_then_the_times_nearest_to_it(school, ask, priya):
    prefers(priya.person, "17:00", "18:00")
    options = ask()["options"]
    # 5:00 and 5:15 PM fit inside it. 4:45 and 5:30 PM are equally far off.
    assert starts(options)[:4] == [at("17:00"), at("17:15"), at("16:45"), at("17:30")]
    assert [option["reason"] for option in options[:3]] == [
        "Your usual time",
        "Your usual time",
        "Close to your usual time",
    ]


def test_times_2_hours_or_more_from_a_preferred_one_gain_nothing(school, ask, priya):
    prefers(priya.person, "17:00", "17:45")
    options = ask()["options"]
    close = [o for o in options if "usual time" in o["reason"]]
    assert min(starts(close)) == at("15:15")
    assert max(starts(close)) == at("18:45")


def test_the_reason_joins_the_two_preferences_that_count_most(school, ask, priya, deepa, car):
    prefers(priya.person, "17:00", "18:00")
    add_lesson(priya.person, deepa, car, at("09:00", YESTERDAY), status="completed")
    best = ask()["options"][0]
    # The same car counts too, but for less than these two.
    assert (starts([best]), best["reason"]) == (
        [at("17:00")],
        "Same instructor, your usual time",
    )


def test_the_instructor_of_the_last_lesson_comes_first(school, ask, priya, deepa, car):
    anil = add_instructor("Anil", hours=("06:00", "20:00"))
    add_lesson(priya.person, deepa, car, at("09:00", YESTERDAY), status="completed")
    latest = add_lesson(priya.person, anil, car, at("17:00", YESTERDAY), status="completed")
    assert named(ask()["options"][0]) == ("Anil", "Car 1")
    # A missed lesson wasn't taught by anyone.
    latest.status = "no_show"
    latest.save()
    assert named(ask()["options"][0]) == ("Deepa", "Car 1")


def test_the_vehicle_of_the_last_lesson_is_the_one_named(school, ask, priya, deepa):
    second = add_vehicle(name="Car 2")
    add_lesson(priya.person, deepa, second, at("09:00", YESTERDAY), status="completed")
    options = ask()["options"]
    assert {named(option) for option in options} == {("Deepa", "Car 2")}
    assert options[0]["reason"] == "Same instructor, same car"


def test_a_scooter_is_not_called_a_car(ask, priya):
    scooter = add_vehicle("scooter", name="Scooter 1")
    deepa = add_instructor(types=["scooter"])
    enrol(priya.person, "two-wheeler", minutes=30, type="scooter")
    add_lesson(priya.person, deepa, scooter, at("09:00", YESTERDAY), status="completed")
    assert ask()["options"][0]["reason"] == "Same instructor, same scooter"


@pytest.mark.parametrize(
    ("area", "has_pickup", "nearby"),
    [("Demo Junction", True, True), ("Elsewhere", True, False), ("Demo Junction", False, False)],
)
def test_an_instructor_already_in_the_learners_area_comes_first(
    school, ask, priya, rohan, car, area, has_pickup, nearby
):
    Person.objects.filter(pk=priya.person_id).update(
        pickup_address="Demo Junction gate", pickup_area="Demo Junction"
    )
    Person.objects.filter(pk=rohan.person_id).update(pickup_area=area)
    anil = add_instructor("Anil", hours=("06:00", "20:00"))
    add_lesson(rohan.person, anil, car, at("10:00"), has_pickup=has_pickup)
    best = ask()["options"][0]
    assert (best["instructor"]["name"] == "Anil") is nearby
    assert (best["reason"] == "Instructor is nearby") is nearby
    if nearby:
        assert starts([best]) == [at("11:00")]


def test_nearby_depends_on_the_lesson_just_before(school, ask, priya, rohan, deepa, car):
    Person.objects.filter(pk=priya.person_id).update(
        pickup_address="Demo Junction gate", pickup_area="Demo Junction"
    )
    Person.objects.filter(pk=rohan.person_id).update(pickup_area="Demo Junction")
    add_lesson(rohan.person, deepa, car, at("10:00"), has_pickup=True)
    other = Person.objects.create(name="Neha", phone="+919800000099", pickup_area="Elsewhere")
    add_lesson(other, deepa, car, at("14:00"), has_pickup=True)
    nearby = [o for o in ask()["options"] if o["reason"] == "Instructor is nearby"]
    assert (min(starts(nearby)), max(starts(nearby))) == (at("11:00"), at("13:00"))


def test_moving_a_lesson_keeps_to_its_own_day_where_it_can(school, ask, priya, deepa, car):
    Shift.objects.update(start_time=time(10), end_time=time(10, 45))
    friday = TUESDAY + timedelta(days=3)
    lesson = add_lesson(priya.person, deepa, car, at("17:00", friday))
    options = ask(TUESDAY, TUESDAY + timedelta(days=7), replacing=lesson.pk)["options"]
    assert [start.date() - friday for start in starts(options)][:3] == [
        timedelta(days=0),
        timedelta(days=-1),
        timedelta(days=1),
    ]
    assert options[0]["reason"] == "Well spaced"


def test_a_new_lesson_is_spaced_evenly_up_to_the_driving_test(school, ask, priya, enrolment):
    Shift.objects.update(start_time=time(10), end_time=time(10, 45))
    # From Monday the 11th to the day before the test is 10 days, for 2 lessons.
    enrolment.included_lessons = 2
    enrolment.save()
    RTOTest.objects.create(person=priya.person, kind="driving", test_on=date(2027, 1, 22))
    options = ask(TUESDAY, TUESDAY + timedelta(days=8))["options"]
    assert starts(options)[0].date() == date(2027, 1, 16)
    assert options[0]["reason"] == "Well spaced"


@pytest.mark.parametrize("result", ["failed", "passed"])
def test_a_finished_driving_test_no_longer_sets_the_spacing(school, ask, priya, enrolment, result):
    enrolment.included_lessons = 2
    enrolment.save()
    for days, outcome in ((1, result), (11, "pending")):
        RTOTest.objects.create(
            person=priya.person,
            kind="driving",
            test_on=TUESDAY + timedelta(days=days - 1),
            result=outcome,
        )
    options = ask(TUESDAY, TUESDAY + timedelta(days=8))["options"]
    assert starts(options)[0].date() == date(2027, 1, 16)


def test_with_near_closeness_replaces_the_preferred_time(school, ask, priya):
    prefers(priya.person, "17:00", "18:00")
    options = ask(near=at("09:00").isoformat())["options"]
    assert starts(options)[:3] == [at("09:00"), at("08:45"), at("09:15")]
    assert [option["reason"] for option in options[:2]] == [
        "The time you asked for",
        "Close to the time you asked for",
    ]
    assert not any("usual" in option["reason"] for option in options)


def test_near_still_finds_the_closest_when_everything_is_hours_away(school, ask):
    Shift.objects.update(start_time=time(15), end_time=time(20))
    options = ask(TUESDAY, TUESDAY + timedelta(days=1), near=at("09:00").isoformat())["options"]
    assert starts(options)[0] == at("15:00")
    assert "asked for" not in options[0]["reason"]


def test_near_outranks_the_same_instructor_and_car_hours_later(
    school, ask, priya, rohan, deepa, car
):
    add_lesson(priya.person, deepa, car, at("09:00", YESTERDAY), status="completed")
    Shift.objects.update(start_time=time(18))
    add_instructor("Anil", hours=("07:00", "07:45"))
    add_vehicle(name="Car 2")
    add_lesson(rohan.person, add_instructor("Sunil", hours=("06:00", "06:15")), car, at("07:00"))
    assert starts(ask(near=at("07:00").isoformat())["options"])[0] == at("07:00")


def test_the_closest_wins_even_when_all_are_days_away(school, ask):
    friday = at("17:00", TUESDAY + timedelta(days=3))
    options = ask(near=friday.isoformat())["options"]
    assert starts(options)[:2] == [at("19:15"), at("19:00")]


def test_near_must_say_its_time_zone(office, priya, log_in):
    query = {"learner_id": priya.person_id, "from": TUESDAY, "to": TUESDAY}
    for near in ("2027-01-12T09:00:00", "soon"):
        response = log_in(office).get("/api/slots", {**query, "near": near})
        assert response.status_code == 422
        assert response.json()["field"] == "near"


def test_ties_go_to_the_earlier_start_then_the_lower_id(school, ask, deepa, car):
    anil = add_instructor("Anil", hours=("06:00", "20:00"))
    add_vehicle(name="Car 2")
    assert deepa.pk < anil.pk
    first = ask()["options"]
    assert [(start, named(o)) for start, o in zip(starts(first), first, strict=True)][:3] == [
        (at("06:00"), ("Deepa", "Car 1")),
        (at("06:00"), ("Anil", "Car 1")),
        (at("06:15"), ("Deepa", "Car 1")),
    ]
    assert ask()["options"] == first


def test_every_option_has_a_reason(school, ask, priya):
    Licence.objects.update(issued_on=date(2026, 12, 1))
    assert all(option["reason"] for option in ask()["options"])
