"""Priority, and placing several learners together.

Nothing in the API uses these until Recovery Plans (ticket 06) and drafting (ticket 19), so these
tests call the scheduling engine's public functions with a school made of plain objects.
"""

from datetime import date, datetime, time, timedelta

import pytest

from scheduling.engine import (
    Booking,
    Instructor,
    Learner,
    Licence,
    Request,
    School,
    Shift,
    Span,
    Vehicle,
    WeeklyHours,
    place_together,
    priority,
)

from .conftest import IST, TUESDAY
from .test_slots import at

TODAY = date(2027, 1, 11)
PAPERS = dict.fromkeys(("insurance", "rc", "puc", "permit"), date(2027, 12, 31))


def days_ago(*days):
    return frozenset(TODAY - timedelta(days=n) for n in days)


def learner(id=1, *, left=15, test_in=20, issued=date(2026, 12, 1), **fields):
    return Learner(
        **{
            "id": id,
            "woman_instructor_must": False,
            "cant": [],
            "licences": [Licence("learners", issued, date(2027, 6, 1))],
            "test_days": frozenset(),
            "booked_test": TODAY + timedelta(days=test_in) if test_in else None,
            "prefer": [],
            "pickup_area": "",
            "last_instructor_id": None,
            "last_vehicle_id": None,
            "lessons_left": left,
            "lesson_days": frozenset(),
            **fields,
        }
    )


def wants(who, *, licence_kind="learners", **fields):
    return Request(
        learner=who,
        vehicle_type="car",
        licence_kind=licence_kind,
        minutes=45,
        has_pickup=False,
        first_day=TUESDAY,
        last_day=TUESDAY,
        **fields,
    )


def school(instructors=1, vehicles=1, hours=("10:00", "10:45"), bookings=()):
    start, end = map(time.fromisoformat, hours)
    shifts = [Shift(WeeklyHours(weekday, start, end), None) for weekday in range(7)]
    return School(
        now=datetime(2027, 1, 11, 6, 15, tzinfo=IST),
        tz=IST,
        instructors=[
            Instructor(n, f"Instructor {n}", False, frozenset(["car"]), shifts, [])
            for n in range(1, instructors + 1)
        ],
        vehicles=[Vehicle(n, f"Car {n}", "car", True, PAPERS) for n in range(1, vehicles + 1)],
        bookings=list(bookings),
    )


# The worked examples in docs/scheduling-engine.md


@pytest.mark.parametrize(
    ("who", "licence_kind", "expected"),
    [
        (learner(left=1, test_in=10), "learners", 0.10),
        (learner(left=15, test_in=None), "full", 0.50),
        (learner(left=15, test_in=20), "learners", 0.75),
        (learner(left=15, test_in=20, lesson_days=days_ago(1, 2, 3)), "learners", 0.375),
    ],
    ids=["nearly done", "refresher", "falling behind", "falling behind, 3 days in a row"],
)
def test_the_worked_examples(who, licence_kind, expected):
    assert priority(wants(who, licence_kind=licence_kind), TODAY) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("days", "expected"),
    [
        (days_ago(0, 1, 2), 0.375),
        (days_ago(1, 2, 3, 4), 0.375),
        (days_ago(1, 2), 0.75),
        (days_ago(1, 2, 4), 0.75),
        (days_ago(2, 3, 4), 0.75),
    ],
    ids=["ending today", "a longer run", "only 2", "with a gap", "ended before yesterday"],
)
def test_only_3_days_in_a_row_up_to_now_halve_it(days, expected):
    assert priority(wants(learner(lesson_days=days)), TODAY) == pytest.approx(expected)


def test_refresher_is_fixed_even_after_3_days_in_a_row():
    tired = learner(lesson_days=days_ago(1, 2, 3))
    assert priority(wants(tired, licence_kind="full"), TODAY) == 0.5


@pytest.mark.parametrize(
    ("who", "expected"),
    [
        # Issued on 22 December, so the test opens on 21 January: 10 days left.
        (learner(left=5, test_in=None, issued=date(2026, 12, 22)), 0.5),
        # A booked test counts first, even when it is later.
        (learner(left=5, test_in=50, issued=date(2026, 12, 22)), 0.1),
        # Issued on 1 December, so that day has passed: 141 days until 1 June.
        (learner(left=141, test_in=None), 1.0),
        (learner(left=3, booked_test=TODAY), 3.0),
    ],
    ids=["test opens", "booked test", "licence expiry", "test today"],
)
def test_which_day_is_counted_to(who, expected):
    assert priority(wants(who), TODAY) == pytest.approx(expected)


# Placing learners together


def test_the_more_urgent_learner_gets_the_contested_slot():
    calm, urgent = wants(learner(1, left=1)), wants(learner(2, left=15))
    first, second = place_together([calm, urgent], school())
    assert (first.request, first.chosen.starts_at) == (urgent, at("10:00"))
    assert (second.request, second.chosen) == (calm, None)
    # What it would take is named, but not applied.
    assert second.slots.closest


def test_equally_urgent_learners_are_placed_in_the_same_order_every_time():
    requests = [wants(learner(2)), wants(learner(1))]
    assert [p.request.learner.id for p in place_together(requests, school())] == [1, 2]
    assert [p.request.learner.id for p in place_together(requests[::-1], school())] == [1, 2]


def test_a_confirmed_lesson_is_never_displaced():
    confirmed = Booking(7, 9, 1, 1, Span(at("10:00"), at("10:45")))
    (placed,) = place_together([wants(learner(left=100))], school(bookings=[confirmed]))
    assert placed.chosen is None


def test_a_learner_placed_twice_still_has_one_lesson_a_day():
    request = wants(learner())
    first, second = place_together([request, request], school(2, 2, ("10:00", "18:00")))
    assert first.chosen
    assert second.chosen is None


def test_15_learners_wanting_7_am_with_9_instructors():
    requests = [wants(learner(id), near=at("07:00")) for id in range(1, 16)]
    placed = place_together(requests, school(9, 15, ("07:00", "14:00")))
    at_seven = [p for p in placed if p.chosen.starts_at == at("07:00")]
    others = [p for p in placed if p not in at_seven]
    assert len(at_seven) == 9
    assert len({p.chosen.instructor.id for p in at_seven}) == 9
    assert len({p.chosen.vehicle.id for p in at_seven}) == 9
    # The first 9 are busy until 7:45, so that is the nearest anyone else can have.
    assert [p.chosen.starts_at for p in others] == [at("07:45")] * 6
