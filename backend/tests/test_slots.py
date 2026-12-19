"""Free times, asked for as a learner or Office would: GET /api/slots.

The school here is as small as it can be: one instructor, one vehicle and one learner. The
instructor's shift is just long enough for one lesson, so there is a single suitable slot, and
each Need is tested by breaking it for that slot alone.
"""

from datetime import date, datetime, time, timedelta

import pytest

from courses.models import Course, Enrolment
from fleet.models import Breakdown, Vehicle, VehicleDueDate
from instructors.models import Instructor, Leave, Shift
from learners.models import Availability, Person
from licensing.models import Licence, RTOTest
from scheduling.models import Lesson

from .conftest import IST

TUESDAY = date(2027, 1, 12)  # The day after the fake clock's Monday
PAPERS = ("insurance", "rc", "puc", "permit")


def at(value, day=TUESDAY):
    return datetime.combine(day, time.fromisoformat(value), IST)


def add_vehicle(type="car", *, name="Car 1"):
    vehicle = Vehicle.objects.create(name=name, type=type, model="Demo", registration=name)
    for kind in PAPERS:
        VehicleDueDate.objects.create(vehicle=vehicle, kind=kind, due_on=date(2027, 12, 31))
    return vehicle


def add_instructor(name="Deepa", *, hours=("10:00", "10:45"), types=("car",), **fields):
    instructor = Instructor.objects.create(name=name, vehicle_types=list(types), **fields)
    Shift.objects.bulk_create(
        Shift(
            instructor=instructor,
            weekday=weekday,
            start_time=time.fromisoformat(hours[0]),
            end_time=time.fromisoformat(hours[1]),
        )
        for weekday in range(7)
    )
    return instructor


def enrol(person, code="car-learner", *, minutes=45, type="car", licence="learners"):
    course = Course.objects.create(
        code=code, name=code, price_paise=1, lesson_minutes=minutes, vehicle_type=type
    )
    Licence.objects.create(
        person=person, kind=licence, issued_on=date(2026, 12, 1), expires_on=date(2027, 6, 1)
    )
    return Enrolment.objects.create(
        person=person, course=course, price_paise=1, included_lessons=20
    )


@pytest.fixture
def slots(office, priya, log_in):
    """Ask, as Office, for Priya's free times."""
    client = log_in(office)

    def ask(first=TUESDAY, last=None, **params):
        params = {"learner_id": priya.person_id, "from": first, "to": last or first, **params}
        response = client.get("/api/slots", params)
        assert response.status_code == 200, response.json()
        return response.json()["options"]

    return ask


def starts(options):
    return [datetime.fromisoformat(option["starts_at"]) for option in options]


@pytest.mark.parametrize(
    ("code", "type", "licence", "minutes", "last"),
    [
        ("two-wheeler", "scooter", "learners", 30, "19:30"),
        ("car-learner", "car", "learners", 45, "19:15"),
        ("refresher", "car", "full", 60, "19:00"),
    ],
)
def test_starts_are_every_15_minutes_from_6_am_and_lessons_end_by_8_pm(
    slots, priya, code, type, licence, minutes, last
):
    add_vehicle(type)
    add_instructor(hours=("05:00", "22:00"), types=[type])
    enrol(priya.person, code, minutes=minutes, type=type, licence=licence)

    options = slots()

    assert starts(options)[:3] == [at("06:00"), at("06:15"), at("06:30")]
    assert starts(options)[-1] == at(last)
    assert {start.minute for start in starts(options)} == {0, 15, 30, 45}
    for option, start in zip(options, starts(options), strict=True):
        assert datetime.fromisoformat(option["ends_at"]) - start == timedelta(minutes=minutes)


@pytest.fixture
def car(db):
    return add_vehicle()


@pytest.fixture
def deepa(db):
    return add_instructor()


@pytest.fixture
def enrolment(priya):
    return enrol(priya.person)


@pytest.fixture
def one_slot(car, deepa, enrolment, slots):
    """Tuesday at 10:00 AM with Deepa in Car 1 is the only suitable slot, until a test breaks it."""
    assert starts(slots()) == [at("10:00")]


def add_lesson(person, instructor, vehicle, start, minutes=45, **fields):
    return Lesson.objects.create(
        **{"kind": "course", "status": "confirmed", **fields},
        person=person,
        instructor=instructor,
        vehicle=vehicle,
        starts_at=start,
        ends_at=start + timedelta(minutes=minutes),
    )


# One test or more for each Need in docs/scheduling-engine.md


@pytest.mark.parametrize("status", ["drafted", "confirmed", "completed", "no_show"])
def test_instructor_free(one_slot, slots, rohan, deepa, status):
    # In a scooter, so that the car itself stays free.
    scooter = add_vehicle("scooter", name="Scooter 1")
    add_lesson(rohan.person, deepa, scooter, at("10:30"), status=status)
    assert slots() == []


def test_vehicle_free(one_slot, slots, rohan, car):
    other = add_instructor("Anil", hours=("12:00", "12:15"))
    add_lesson(rohan.person, other, car, at("10:30"))
    assert slots() == []


@pytest.mark.parametrize("status", ["cancelled_by_learner", "cancelled_by_school"])
def test_a_cancelled_lesson_frees_its_slot(one_slot, slots, priya, deepa, car, status):
    add_lesson(priya.person, deepa, car, at("10:00"), status=status)
    assert starts(slots()) == [at("10:00")]


def test_lessons_can_follow_one_another_without_a_gap(one_slot, slots, rohan, deepa, car):
    add_lesson(rohan.person, deepa, car, at("09:15"))
    add_lesson(rohan.person, deepa, car, at("10:45"))
    assert starts(slots()) == [at("10:00")]


def test_learner_free(one_slot, slots, priya):
    # ONE_A_DAY also refuses this. Only near misses, in ticket 04, can tell the two apart.
    other = add_instructor("Anil", hours=("12:00", "12:15"))
    add_lesson(priya.person, other, add_vehicle(name="Car 2"), at("10:30"))
    assert slots() == []


def test_one_a_day(one_slot, slots, priya, deepa, car):
    add_lesson(priya.person, deepa, car, at("17:00"))
    assert slots() == []
    assert starts(slots(TUESDAY + timedelta(days=1))) == [at("10:00", TUESDAY + timedelta(days=1))]


def test_one_a_day_counts_a_driving_test_with_no_lesson_record(one_slot, slots, priya):
    RTOTest.objects.create(person=priya.person, kind="driving", test_on=TUESDAY)
    assert slots() == []


def test_one_a_day_counts_a_driving_test_whose_car_was_cancelled(
    one_slot, slots, priya, deepa, car
):
    test = add_lesson(
        priya.person, deepa, car, at("17:00"), kind="test", status="cancelled_by_school"
    )
    RTOTest.objects.create(person=priya.person, kind="driving", test_on=TUESDAY, lesson=test)
    assert slots() == []


def test_moving_a_driving_test_ignores_its_own_day(one_slot, slots, priya, deepa, car):
    test = add_lesson(priya.person, deepa, car, at("17:00"), kind="test")
    RTOTest.objects.create(person=priya.person, kind="driving", test_on=TUESDAY, lesson=test)
    assert slots() == []
    assert starts(slots(replacing=test.pk)) == [at("10:00")]


def test_vehicle_type(one_slot, slots, car):
    Vehicle.objects.filter(pk=car.pk).update(type="scooter")
    assert slots() == []


def test_vehicle_fit_while_broken_down(one_slot, slots, car, office):
    breakdown = Breakdown.objects.create(vehicle=car, reported_by=office, reported_at=at("08:00"))
    assert slots() == []
    Breakdown.objects.filter(pk=breakdown.pk).update(returned_at=at("09:00"))
    assert starts(slots()) == [at("10:00")]


@pytest.mark.parametrize("paper", PAPERS)
def test_vehicle_fit_up_to_and_including_the_day_a_paper_runs_out(one_slot, slots, car, paper):
    car.due_dates.filter(kind=paper).update(due_on=date(2027, 1, 17))
    options = slots(date(2027, 1, 17), date(2027, 1, 18))
    assert starts(options) == [at("10:00", date(2027, 1, 17))]


def test_vehicle_fit_uses_the_latest_paper_of_each_kind(one_slot, slots, car):
    VehicleDueDate.objects.create(vehicle=car, kind="insurance", due_on=date(2027, 1, 1))
    assert starts(slots()) == [at("10:00")]


def test_vehicle_fit_needs_every_paper_on_record(one_slot, slots, car):
    car.due_dates.filter(kind="insurance").delete()
    assert slots() == []


def test_vehicle_fit_is_not_affected_by_a_late_service(one_slot, slots, car):
    VehicleDueDate.objects.create(vehicle=car, kind="service", due_on=date(2027, 1, 1))
    assert starts(slots()) == [at("10:00")]


def test_instructor_qualified(one_slot, slots):
    Instructor.objects.update(vehicle_types=["scooter"])
    assert slots() == []


def test_instructor_on_shift(one_slot, slots):
    Shift.objects.filter(weekday=1).delete()  # Tuesday
    assert slots() == []


def test_instructor_on_shift_for_the_whole_lesson(one_slot, slots):
    Shift.objects.update(end_time=time(10, 44))
    assert slots() == []


def test_instructor_on_shift_but_on_a_break(one_slot, slots):
    Shift.objects.update(break_start=time(10, 30), break_end=time(10, 35))
    assert slots() == []


def test_instructor_on_shift_but_on_leave(one_slot, slots, deepa):
    Leave.objects.create(instructor=deepa, starts_at=at("10:30"), ends_at=at("12:00"))
    assert slots() == []


def test_woman_instructor(one_slot, slots, priya, deepa):
    Person.objects.filter(pk=priya.person_id).update(woman_instructor_must=True)
    assert slots() == []
    Instructor.objects.filter(pk=deepa.pk).update(is_woman=True)
    assert starts(slots()) == [at("10:00")]


def test_learner_available(one_slot, slots, priya):
    cant = {"person": priya.person, "from_time": time(10, 30), "to_time": time(12)}
    Availability.objects.create(**cant, weekday=2, kind="cant")  # Wednesday
    Availability.objects.create(**cant, weekday=1, kind="prefer")
    assert starts(slots()) == [at("10:00")]
    Availability.objects.create(**cant, weekday=1, kind="cant")
    assert slots() == []


def test_licence_valid_from_issue_to_expiry(one_slot, slots):
    Licence.objects.update(issued_on=date(2027, 1, 13), expires_on=date(2027, 1, 14))
    options = slots(TUESDAY, date(2027, 1, 15))
    assert [start.date().day for start in starts(options)] == [13, 14]


def test_licence_valid_needs_a_licence(one_slot, slots):
    Licence.objects.all().delete()
    assert slots() == []


def test_licence_valid_needs_a_full_licence_for_refresher(one_slot, slots):
    Course.objects.update(code="refresher")
    assert slots() == []
    Licence.objects.update(kind="full")
    assert starts(slots()) == [at("10:00")]


@pytest.mark.parametrize("hours", [("05:45", "06:30"), ("19:30", "20:15")])
def test_opening_hours(one_slot, slots, hours):
    start, end = map(time.fromisoformat, hours)
    Shift.objects.update(start_time=start, end_time=end)
    assert slots() == []


# Pick-up, moving a lesson and the past


@pytest.mark.parametrize("shared", ["instructor", "vehicle"])
def test_a_pickup_keeps_the_instructor_and_vehicle_busy_for_15_minutes_before(
    one_slot, slots, priya, rohan, deepa, car, shared
):
    Shift.objects.update(start_time=time(9, 45))
    # Until 9:50, in a scooter or with someone whose own shift has no room for Priya.
    if shared == "instructor":
        resources = deepa, add_vehicle("scooter", name="Scooter 1")
    else:
        resources = add_instructor("Anil", hours=("12:00", "12:15")), car
    add_lesson(rohan.person, *resources, at("09:00"), minutes=50)
    assert starts(slots()) == [at("10:00")]
    Person.objects.filter(pk=priya.person_id).update(pickup_address="Demo Junction gate")
    assert slots() == []


def test_a_pickup_must_fit_inside_the_shift(one_slot, slots, priya):
    Person.objects.filter(pk=priya.person_id).update(pickup_address="Demo Junction gate")
    assert slots() == []
    Shift.objects.update(start_time=time(9, 45))
    assert starts(slots()) == [at("10:00")]


def test_another_learners_pickup_blocks_the_15_minutes_before_it(
    one_slot, slots, rohan, deepa, car
):
    lesson = add_lesson(rohan.person, deepa, car, at("10:45"))
    assert starts(slots()) == [at("10:00")]
    Lesson.objects.filter(pk=lesson.pk).update(has_pickup=True)
    assert slots() == []


def test_replacing_ignores_the_lesson_being_moved(one_slot, slots, priya, deepa, car):
    lesson = add_lesson(priya.person, deepa, car, at("10:00"))
    assert slots() == []
    assert starts(slots(replacing=lesson.pk)) == [at("10:00")]


def test_replacing_still_respects_other_lessons(one_slot, slots, priya, rohan, deepa, car):
    moving = add_lesson(priya.person, deepa, car, at("17:00"))
    add_lesson(rohan.person, deepa, car, at("10:00"))
    assert slots(replacing=moving.pk) == []


def test_replacing_keeps_the_length_vehicle_type_and_pickup_of_the_lesson(
    one_slot, slots, priya, deepa, car
):
    # A trial from before Priya enrolled for a scooter course: no enrolment of its own.
    Course.objects.update(vehicle_type="scooter", lesson_minutes=30)
    Shift.objects.update(start_time=time(9, 45))
    trial = add_lesson(priya.person, deepa, car, at("10:00"), kind="trial", has_pickup=True)

    (option,) = slots(replacing=trial.pk)

    assert (option["starts_at"], option["ends_at"]) == (
        "2027-01-12T10:00:00+05:30",
        "2027-01-12T10:45:00+05:30",
    )


def test_no_slot_is_in_the_past(one_slot, slots, clock):
    clock.set(at("10:00"))
    assert starts(slots(TUESDAY - timedelta(days=1), TUESDAY)) == [at("10:00")]
    clock.advance(seconds=1)
    assert slots(TUESDAY - timedelta(days=1), TUESDAY) == []


def test_a_pickup_cannot_have_to_set_off_in_the_past(one_slot, slots, priya, clock):
    Person.objects.filter(pk=priya.person_id).update(pickup_address="Demo Junction gate")
    Shift.objects.update(start_time=time(9, 45))
    clock.set(at("09:45"))
    assert starts(slots()) == [at("10:00")]
    clock.advance(minutes=1)
    assert slots() == []


# What an option looks like, and who may ask


def test_each_time_is_offered_once_for_each_instructor(one_slot, slots, car, deepa):
    anil = add_instructor("Anil")
    add_vehicle(name="Car 2")
    expected = {
        "vehicle": {"id": str(car.pk), "name": "Car 1"},
        "starts_at": "2027-01-12T10:00:00+05:30",
        "ends_at": "2027-01-12T10:45:00+05:30",
    }
    assert slots() == [
        {"instructor": {"id": str(deepa.pk), "name": "Deepa"}, **expected},
        {"instructor": {"id": str(anil.pk), "name": "Anil"}, **expected},
    ]


def test_a_learner_sees_only_their_own_free_times(one_slot, priya, rohan, log_in):
    query = {"learner_id": priya.person_id, "from": TUESDAY, "to": TUESDAY}
    assert len(log_in(priya).get("/api/slots", query).json()["options"]) == 1
    response = log_in(rohan).get("/api/slots", query)
    assert response.status_code == 403
    assert response.json()["code"] == "NOT_ALLOWED"


def test_an_instructor_cannot_ask_for_free_times(one_slot, priya, suresh, log_in):
    query = {"learner_id": priya.person_id, "from": TUESDAY, "to": TUESDAY}
    assert log_in(suresh).get("/api/slots", query).status_code == 403


@pytest.mark.parametrize("status", ["confirmed", "completed"])
def test_replacing_must_be_an_unfinished_lesson_of_the_learners_own(
    one_slot, priya, rohan, deepa, car, log_in, status
):
    owner = rohan if status == "confirmed" else priya
    lesson = add_lesson(owner.person, deepa, car, at("17:00"), status=status)
    query = {"learner_id": priya.person_id, "from": TUESDAY, "to": TUESDAY, "replacing": lesson.pk}
    response = log_in(priya).get("/api/slots", query)
    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_someone_with_no_course_has_no_free_times_to_find(office, priya, log_in):
    query = {"learner_id": priya.person_id, "from": TUESDAY, "to": TUESDAY}
    assert log_in(office).get("/api/slots", query).status_code == 404


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"learner_id": ""}, "learner_id"),
        ({"from": "soon"}, "from"),
        ({"to": "2027-01-11"}, "to"),
        ({"to": "2027-01-27"}, "to"),
        ({"replacing": "x"}, "replacing"),
    ],
)
def test_a_question_that_makes_no_sense_is_refused(office, priya, log_in, change, field):
    query = {"learner_id": priya.person_id, "from": TUESDAY, "to": TUESDAY, **change}
    response = log_in(office).get("/api/slots", query)
    assert response.status_code == 422
    assert response.json()["field"] == field


def test_the_widest_search_is_a_week_either_side_of_a_day(one_slot, slots):
    assert len(slots(TUESDAY, TUESDAY + timedelta(days=14))) == 15


@pytest.mark.parametrize("day", ["0001-01-01", "9999-12-31"])
def test_dates_at_the_ends_of_the_calendar_find_nothing(one_slot, slots, day):
    assert slots(day, day) == []
