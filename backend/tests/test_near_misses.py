"""The closest options when nothing meets every Need: GET /api/slots.

Deepa and Car 1 can teach Priya on Tuesday at 10:00 AM only, until a test breaks it.
"""

from datetime import date, time

import pytest

from fleet.models import Breakdown
from instructors.models import Instructor, Leave, Shift
from learners.models import Availability, Person
from licensing.models import Licence
from scheduling.models import Lesson

from .conftest import TUESDAY
from .test_ranked_times import prefers
from .test_slots import add_instructor, add_lesson, add_vehicle, at, enrol, starts


@pytest.fixture
def car(db):
    return add_vehicle()


@pytest.fixture
def deepa(db):
    return add_instructor()


@pytest.fixture
def school(car, deepa, priya):
    enrol(priya.person)


def breaks(answer):
    """The Needs broken by each near miss at 10:00 AM."""
    assert answer["options"] == []
    return [
        miss["breaks"]
        for miss, start in zip(answer["closest"], starts(answer["closest"]), strict=True)
        if start == at("10:00")
    ]


def test_there_are_none_while_anything_meets_every_need(school, ask):
    answer = ask()
    assert len(answer["options"]) == 1
    assert answer["closest"] == []


def test_a_near_miss_names_the_slot_and_the_need_it_breaks(school, ask, priya, deepa, car):
    Person.objects.filter(pk=priya.person_id).update(woman_instructor_must=True)
    answer = ask()
    assert answer["options"] == []
    assert answer["closest"][0] == {
        "instructor": {"id": str(deepa.pk), "name": "Deepa"},
        "vehicle": {"id": str(car.pk), "name": "Car 1"},
        "starts_at": "2027-01-12T10:00:00+05:30",
        "ends_at": "2027-01-12T10:45:00+05:30",
        "breaks": ["WOMAN_INSTRUCTOR"],
    }


def test_learner_free_is_named_apart_from_one_a_day(school, ask, priya):
    other = add_instructor("Anil", hours=("06:00", "06:15"))
    lesson = add_lesson(priya.person, other, add_vehicle(name="Car 2"), at("17:00"))
    assert breaks(ask(near=at("10:00").isoformat()))[0] == ["ONE_A_DAY"]
    Lesson.objects.filter(pk=lesson.pk).update(starts_at=at("10:30"), ends_at=at("11:15"))
    assert breaks(ask(near=at("10:00").isoformat()))[0] == ["LEARNER_FREE", "ONE_A_DAY"]


def broken_down(car, office, **_):
    Breakdown.objects.create(vehicle=car, reported_by=office, reported_at=at("08:00"))


def on_leave(deepa, **_):
    Leave.objects.create(instructor=deepa, starts_at=at("10:30"), ends_at=at("12:00"))


def not_qualified(**_):
    Instructor.objects.update(vehicle_types=["scooter"])


def cant(priya, **_):
    Availability.objects.create(
        person=priya.person, weekday=1, from_time=time(6), to_time=time(20), kind="cant"
    )


def no_licence(**_):
    Licence.objects.all().delete()


def teaching(deepa, rohan, **_):
    add_lesson(rohan.person, deepa, add_vehicle("scooter", name="Scooter 1"), at("10:00"))


def in_use(car, rohan, **_):
    add_lesson(rohan.person, add_instructor("Anil", hours=("06:00", "06:15")), car, at("10:00"))


@pytest.mark.parametrize(
    ("change", "need"),
    [
        (broken_down, "VEHICLE_FIT"),
        (on_leave, "INSTRUCTOR_ON_SHIFT"),
        (not_qualified, "INSTRUCTOR_QUALIFIED"),
        (cant, "LEARNER_AVAILABLE"),
        (no_licence, "LICENCE_VALID"),
        (teaching, "INSTRUCTOR_FREE"),
        (in_use, "VEHICLE_FREE"),
    ],
)
def test_each_need_is_named(school, ask, priya, rohan, deepa, car, office, change, need):
    change(priya=priya, rohan=rohan, deepa=deepa, car=car, office=office)
    assert breaks(ask(near=at("10:00").isoformat()))[0] == [need]


def test_fewest_broken_needs_come_first_then_the_preferred_time(school, ask, priya):
    Shift.objects.update(end_time=time(20))
    cant(priya)
    prefers(priya.person, "17:00", "17:45")
    closest = ask()["closest"]
    assert starts(closest) == [at("17:00"), at("16:45"), at("17:15")]
    assert {tuple(miss["breaks"]) for miss in closest} == {("LEARNER_AVAILABLE",)}


def test_with_near_they_are_the_closest_to_that_time(school, ask, priya):
    Shift.objects.update(end_time=time(20))
    cant(priya)
    closest = ask(near=at("14:00").isoformat())["closest"]
    assert starts(closest) == [at("14:00"), at("13:45"), at("14:15")]


def test_a_vehicle_of_the_wrong_type_is_never_suggested(school, ask, car):
    add_vehicle("scooter", name="Scooter 1")
    car.due_dates.filter(kind="puc").update(due_on=date(2027, 1, 1))
    closest = ask()["closest"]
    assert {miss["vehicle"]["name"] for miss in closest} == {"Car 1"}


def test_they_are_never_in_the_past(school, ask, clock):
    clock.set(at("19:00"))
    answer = ask()
    assert answer["options"] == []
    assert starts(answer["closest"]) == [at("19:00"), at("19:15")]
    clock.advance(days=1)
    assert ask(TUESDAY, TUESDAY) == {"options": [], "closest": []}


def test_what_office_could_agree_comes_before_what_nobody_can_change(school, ask, priya, rohan):
    Person.objects.filter(pk=priya.person_id).update(woman_instructor_must=True)
    meera = add_instructor("Meera", is_woman=True)
    add_lesson(rohan.person, meera, add_vehicle(name="Car 2"), at("10:00"))
    # Meera is off shift at 6:00 AM, which is earlier but can't be overridden.
    best = ask()["closest"][0]
    assert (best["instructor"]["name"], starts([best]), best["breaks"]) == (
        "Deepa",
        [at("10:00")],
        ["WOMAN_INSTRUCTOR"],
    )


def test_a_near_miss_is_never_booked(school, ask, priya, office, log_in):
    cant(priya)
    assert ask()["closest"]
    assert log_in(office).get("/api/day", {"date": TUESDAY}).json()["lessons"] == []
