"""The scheduling engine: see docs/scheduling-engine.md.

It is given the school as plain objects and returns slots. It reads nothing, writes nothing and
tells nobody, so it has no Django imports.
"""

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta, tzinfo
from enum import StrEnum
from heapq import nsmallest
from typing import NamedTuple

from config.school import (
    CLOSE_TO_A_TIME,
    MOST_NEAR_MISSES,
    PICKUP_BUFFER,
    PREFERENCE_POINTS,
    REFRESHER_PRIORITY,
    TEST_OPENS_AFTER,
    TIRING_RUN_DAYS,
    TIRING_RUN_FACTOR,
    WELL_SPACED_DAYS,
)

OPENS = time(6)
CLOSES = time(20)
STEP = timedelta(minutes=15)
PAPERS = ("insurance", "rc", "puc", "permit")  # A late service doesn't block a vehicle


class Need(StrEnum):
    INSTRUCTOR_FREE = "INSTRUCTOR_FREE"
    VEHICLE_FREE = "VEHICLE_FREE"
    LEARNER_FREE = "LEARNER_FREE"
    ONE_A_DAY = "ONE_A_DAY"
    VEHICLE_FIT = "VEHICLE_FIT"
    INSTRUCTOR_QUALIFIED = "INSTRUCTOR_QUALIFIED"
    INSTRUCTOR_ON_SHIFT = "INSTRUCTOR_ON_SHIFT"
    WOMAN_INSTRUCTOR = "WOMAN_INSTRUCTOR"
    LEARNER_AVAILABLE = "LEARNER_AVAILABLE"
    LICENCE_VALID = "LICENCE_VALID"
    # VEHICLE_TYPE and OPENING_HOURS have no check: no slot that breaks them is ever generated.


# Office may knowingly break these, once agreed with the learner.
OVERRIDABLE = {Need.LEARNER_AVAILABLE, Need.WOMAN_INSTRUCTOR, Need.ONE_A_DAY}


class Span(NamedTuple):
    """A stretch of time. The end isn't part of it, so one can follow another without a gap."""

    start: datetime
    end: datetime

    def overlaps(self, other: "Span") -> bool:
        return self.start < other.end and other.start < self.end

    def contains(self, other: "Span") -> bool:
        return self.start <= other.start and other.end <= self.end


@dataclass(frozen=True)
class WeeklyHours:
    """Hours in the school's local time, repeated every week. Monday is 0."""

    weekday: int
    start: time
    end: time

    def on(self, day: date, tz: tzinfo) -> Span | None:
        if day.weekday() != self.weekday:
            return None
        return Span(datetime.combine(day, self.start, tz), datetime.combine(day, self.end, tz))


@dataclass(frozen=True)
class Shift:
    hours: WeeklyHours
    rest: WeeklyHours | None


@dataclass(frozen=True)
class Instructor:
    id: int
    name: str
    is_woman: bool
    vehicle_types: frozenset[str]
    shifts: list[Shift]
    leave: list[Span]


@dataclass(frozen=True)
class Vehicle:
    id: int
    name: str
    type: str
    in_service: bool
    papers: dict[str, date]  # The last day each kind is valid


@dataclass(frozen=True)
class Booking:
    """A lesson or driving test that holds its slot."""

    lesson_id: int | None  # None while it is only proposed
    learner_id: int
    instructor_id: int
    vehicle_id: int
    busy: Span  # Any pick-up included
    pickup_area: str = ""  # Empty without a pick-up


@dataclass(frozen=True)
class School:
    """The state of the school that matters to one search."""

    now: datetime
    tz: tzinfo
    instructors: list[Instructor]
    vehicles: list[Vehicle]
    bookings: list[Booking]


@dataclass(frozen=True)
class Licence:
    kind: str
    issued_on: date
    expires_on: date


@dataclass(frozen=True)
class Learner:
    id: int
    woman_instructor_must: bool
    cant: list[WeeklyHours]
    licences: list[Licence]
    test_days: frozenset[date]  # Driving tests, except one being moved
    booked_test: date | None  # Their next driving test, even one being moved
    prefer: list[WeeklyHours]
    pickup_area: str
    last_instructor_id: int | None  # Who taught their last lesson, and in what
    last_vehicle_id: int | None
    lessons_left: int
    lesson_days: frozenset[date]  # Days on which they have already had a lesson


@dataclass(frozen=True)
class Request:
    learner: Learner
    vehicle_type: str
    licence_kind: str
    minutes: int
    has_pickup: bool
    first_day: date
    last_day: date  # Included
    replacing: int | None = None  # Ignore this lesson when checking clashes
    near: datetime | None = None  # As close as possible to this, whatever times they prefer
    ideal_day: date | None = None  # Where even spacing would put the lesson

    @property
    def pickup_area(self) -> str:
        return self.learner.pickup_area if self.has_pickup else ""

    def busy(self, lesson: Span) -> Span:
        """How long the lesson keeps its instructor and vehicle, any pick-up included."""
        return Span(lesson.start - PICKUP_BUFFER, lesson.end) if self.has_pickup else lesson


@dataclass(frozen=True)
class Option:
    instructor: Instructor
    vehicle: Vehicle
    starts_at: datetime
    ends_at: datetime
    score: float
    reason: str


@dataclass(frozen=True)
class NearMiss:
    instructor: Instructor
    vehicle: Vehicle
    starts_at: datetime
    ends_at: datetime
    breaks: list[Need]


class Slots(NamedTuple):
    options: list[Option]  # Best first
    closest: list[NearMiss]  # Only when there are no options, and never applied automatically


class Placement(NamedTuple):
    request: Request
    chosen: Option | None  # The best option, if there was one
    slots: Slots


@dataclass(frozen=True)
class _Start:
    """One time to try. A pick-up makes `busy` start before the lesson does."""

    day: date
    lesson: Span
    busy: Span


def find_slots(request: Request, school: School) -> Slots:
    """Every slot that breaks no Need, best first. Without any, the few that come closest.

    Equal scores go to the start closest to `near` if it is set, then to the earlier start, then to
    the lowest instructor and vehicle id.
    """
    tries = _tries(request, school)
    options = [
        Option(
            instructor.resource,
            vehicle.resource,
            *attempt.start.lesson,
            *_add_up(attempt, instructor, vehicle),
        )
        for attempt in tries
        if not attempt.learner_breaks
        for instructor in attempt.instructors
        if not instructor.breaks
        for vehicle in attempt.vehicles
        if not vehicle.breaks
    ]
    if not options:
        return Slots([], _closest(request, tries))
    options.sort(
        key=lambda o: (
            -o.score,
            _distance(request, o.starts_at),
            o.starts_at,
            o.instructor.id,
            o.vehicle.id,
        )
    )
    return Slots(options, [])


def _distance(request: Request, starts_at: datetime) -> timedelta:
    return abs(starts_at - request.near) if request.near else timedelta()


def _hardness(breaks: list[Need]) -> tuple[int, int]:
    """Lower is closer to possible. What nobody can override counts before everything else."""
    return sum(need not in OVERRIDABLE for need in breaks), len(breaks)


def _closest(request: Request, tries: list["_Try"]) -> list[NearMiss]:
    """Those Office could agree to first, then fewest broken Needs, then ranked as options are.
    Like a learner's free times, each time is given once for each instructor, with the best vehicle.
    """
    ranked = []
    for attempt in tries:
        if not attempt.vehicles:
            continue
        vehicle = min(
            attempt.vehicles, key=lambda v: (_hardness(v.breaks), -v.mark.points, v.resource.id)
        )
        for instructor in attempt.instructors:
            breaks = [*instructor.breaks, *vehicle.breaks, *attempt.learner_breaks]
            score, _ = _add_up(attempt, instructor, vehicle)
            starts_at = attempt.start.lesson.start
            rank = (
                _hardness(breaks),
                -score,
                _distance(request, starts_at),
                starts_at,
                instructor.resource.id,
            )
            miss = NearMiss(instructor.resource, vehicle.resource, *attempt.start.lesson, breaks)
            ranked.append((rank, miss))
    best = nsmallest(MOST_NEAR_MISSES, ranked, key=lambda pair: pair[0])
    return [miss for _, miss in best]


def _tries(request: Request, school: School) -> list["_Try"]:
    """Every start in the window, with how each instructor and suitable vehicle fares at it."""
    bookings = defaultdict(list)
    for booking in school.bookings:
        if request.replacing is None or booking.lesson_id != request.replacing:
            day = booking.busy.start.astimezone(school.tz).date()
            bookings["instructor", booking.instructor_id, day].append(booking)
            bookings["vehicle", booking.vehicle_id, day].append(booking)
            bookings["learner", booking.learner_id, day].append(booking)

    vehicles = [vehicle for vehicle in school.vehicles if vehicle.type == request.vehicle_type]
    tries = []
    for start in _starts(request, school):

        def booked(role, id, day=start.day):
            return bookings.get((role, id, day), [])

        instructors = []
        for instructor in school.instructors:
            lessons = booked("instructor", instructor.id)
            instructors.append(
                _Fit(
                    instructor,
                    list(_instructor_breaks(request, start, instructor, lessons, school.tz)),
                    _instructor_mark(request, instructor),
                    _travel_mark(request, start, lessons),
                )
            )
        tries.append(
            _Try(
                start,
                list(
                    _learner_breaks(
                        request, start, booked("learner", request.learner.id), school.tz
                    )
                ),
                instructors,
                [
                    _Fit(
                        vehicle,
                        list(_vehicle_breaks(start, vehicle, booked("vehicle", vehicle.id))),
                        _vehicle_mark(request, vehicle),
                    )
                    for vehicle in vehicles
                ],
                _time_mark(request, start, school.tz),
                _spacing_mark(request, start),
            )
        )
    return tries


def deadline(learner: Learner, today: date) -> date | None:
    """The day a learner's lessons have to be finished by: their driving test, or the first day
    they could take it, or the end of their learner's licence. It means nothing for Refresher learners.
    """
    if learner.booked_test and learner.booked_test >= today:
        return learner.booked_test
    licences = [licence for licence in learner.licences if licence.kind == "learners"]
    if not licences:
        return None
    licence = max(licences, key=lambda licence: licence.issued_on)
    opens = licence.issued_on + TEST_OPENS_AFTER
    return opens if opens >= today else licence.expires_on


def priority(request: Request, today: date) -> float:
    """How urgently a learner needs open slots. Higher is more urgent."""
    learner = request.learner
    if request.licence_kind == "full":
        return REFRESHER_PRIORITY
    finish_by = deadline(learner, today)
    if finish_by is None:
        return 0
    value = learner.lessons_left / max(1, (finish_by - today).days)
    # Today counts towards a run, but not having had a lesson yet today doesn't end one.
    latest = today if today in learner.lesson_days else today - timedelta(days=1)
    run = {latest - timedelta(days=n) for n in range(TIRING_RUN_DAYS)}
    return value * TIRING_RUN_FACTOR if run <= learner.lesson_days else value


def place_together(requests: list[Request], school: School) -> list[Placement]:
    """Give each learner their best option, most urgent first, as if those before had booked.

    Lessons already in the school keep their slots, including any being replaced: only the
    learner moving a lesson can use its old slot, as the move may yet not be approved.
    """
    today = school.now.astimezone(school.tz).date()
    placements = []
    for request in sorted(requests, key=lambda r: (-priority(r, today), r.learner.id)):
        slots = find_slots(request, school)
        chosen = slots.options[0] if slots.options else None
        placements.append(Placement(request, chosen, slots))
        if chosen:
            booking = Booking(
                lesson_id=None,
                learner_id=request.learner.id,
                instructor_id=chosen.instructor.id,
                vehicle_id=chosen.vehicle.id,
                busy=request.busy(Span(chosen.starts_at, chosen.ends_at)),
                pickup_area=request.pickup_area,
            )
            school = replace(school, bookings=[*school.bookings, booking])
    return placements


def _starts(request: Request, school: School) -> Iterator[_Start]:
    """Every time within opening hours that nobody has to set off for in the past."""
    length = timedelta(minutes=request.minutes)
    for offset in range((request.last_day - request.first_day).days + 1):
        day = request.first_day + timedelta(days=offset)
        start = datetime.combine(day, OPENS, school.tz)
        closes = datetime.combine(day, CLOSES, school.tz)
        while (end := start + length) <= closes:
            lesson = Span(start, end)
            busy = request.busy(lesson)
            if busy.start >= school.now:
                yield _Start(day, lesson, busy)
            start += STEP


def _clashes(span: Span, bookings: list[Booking]) -> bool:
    return any(span.overlaps(booking.busy) for booking in bookings)


# Each of these gives the Needs that one part of a slot would break.


def _learner_breaks(
    request: Request, start: _Start, booked: list[Booking], tz: tzinfo
) -> Iterator[Need]:
    learner = request.learner
    if _clashes(start.busy, booked):
        yield Need.LEARNER_FREE
    if booked or start.day in learner.test_days:
        yield Need.ONE_A_DAY
    if any(
        (cant := hours.on(start.day, tz)) and cant.overlaps(start.lesson) for hours in learner.cant
    ):
        yield Need.LEARNER_AVAILABLE
    if not has_valid_licence(request, start.day):
        yield Need.LICENCE_VALID


def has_valid_licence(request: Request, day: date) -> bool:
    return any(
        licence.kind == request.licence_kind and licence.issued_on <= day <= licence.expires_on
        for licence in request.learner.licences
    )


def _vehicle_breaks(start: _Start, vehicle: Vehicle, booked: list[Booking]) -> Iterator[Need]:
    # A paper that was never recorded counts as missing, not as valid.
    if not vehicle.in_service or any(
        kind not in vehicle.papers or vehicle.papers[kind] < start.day for kind in PAPERS
    ):
        yield Need.VEHICLE_FIT
    if _clashes(start.busy, booked):
        yield Need.VEHICLE_FREE


def _instructor_breaks(
    request: Request, start: _Start, instructor: Instructor, booked: list[Booking], tz: tzinfo
) -> Iterator[Need]:
    if request.vehicle_type not in instructor.vehicle_types:
        yield Need.INSTRUCTOR_QUALIFIED
    if request.learner.woman_instructor_must and not instructor.is_woman:
        yield Need.WOMAN_INSTRUCTOR
    if not instructor_on_shift(instructor, start.busy, tz):
        yield Need.INSTRUCTOR_ON_SHIFT
    if _clashes(start.busy, booked):
        yield Need.INSTRUCTOR_FREE


def instructor_on_shift(instructor: Instructor, busy: Span, tz: tzinfo) -> bool:
    """Whether the whole busy interval fits a shift without a break or leave."""
    day = busy.start.astimezone(tz).date()
    on_shift = any(
        (hours := shift.hours.on(day, tz))
        and hours.contains(busy)
        and not (shift.rest and shift.rest.on(day, tz).overlaps(busy))
        for shift in instructor.shifts
    )
    return on_shift and not any(busy.overlaps(leave) for leave in instructor.leave)


# Each of these gives the points that one Preference earns, and the words for it.


class _Mark(NamedTuple):
    points: float
    reason: str = ""


NOTHING = _Mark(0)


def _instructor_mark(request: Request, instructor: Instructor) -> _Mark:
    if instructor.id != request.learner.last_instructor_id:
        return NOTHING
    return _Mark(PREFERENCE_POINTS.same_instructor, "Same instructor")


def _vehicle_mark(request: Request, vehicle: Vehicle) -> _Mark:
    if vehicle.id != request.learner.last_vehicle_id:
        return NOTHING
    return _Mark(PREFERENCE_POINTS.same_vehicle, f"Same {vehicle.type}")


def _time_mark(request: Request, start: _Start, tz: tzinfo) -> _Mark:
    full = PREFERENCE_POINTS.preferred_time
    if request.near:
        wanted = "the time you asked for"
        gap = _distance(request, start.lesson.start)
    else:
        wanted = "your usual time"
        gaps = [
            _gap(start.lesson, span)
            for hours in request.learner.prefer
            if (span := hours.on(start.day, tz))
        ]
        gap = min(gaps, default=CLOSE_TO_A_TIME)
    if gap >= CLOSE_TO_A_TIME:
        return NOTHING
    points = full * (1 - gap / CLOSE_TO_A_TIME)
    return _Mark(points, f"Close to {wanted}" if gap else wanted[0].upper() + wanted[1:])


def _gap(lesson: Span, preferred: Span) -> timedelta:
    """How far the lesson would have to move to fit. One too long to fit should start with it."""
    latest = max(preferred.start, preferred.end - (lesson.end - lesson.start))
    return max(preferred.start - lesson.start, lesson.start - latest, timedelta())


def _spacing_mark(request: Request, start: _Start) -> _Mark:
    if request.ideal_day is None:
        return NOTHING
    days = abs((start.day - request.ideal_day).days)
    if days > WELL_SPACED_DAYS:
        return NOTHING
    return _Mark(
        PREFERENCE_POINTS.even_spacing * (1 - days / (WELL_SPACED_DAYS + 1)), "Well spaced"
    )


def _travel_mark(request: Request, start: _Start, booked: list[Booking]) -> _Mark:
    """Whether the instructor's lesson just before this one is in the same pick-up area."""
    before = [booking for booking in booked if booking.busy.end <= start.busy.start]
    if not request.pickup_area or not before:
        return NOTHING
    if max(before, key=lambda booking: booking.busy.end).pickup_area != request.pickup_area:
        return NOTHING
    return _Mark(PREFERENCE_POINTS.short_travel, "Instructor is nearby")


class _Fit(NamedTuple):
    """How one instructor or vehicle fares at one start."""

    resource: Instructor | Vehicle
    breaks: list[Need]
    mark: _Mark  # For being the same as last time
    travel: _Mark = NOTHING


class _Try(NamedTuple):
    start: _Start
    learner_breaks: list[Need]
    instructors: list[_Fit]
    vehicles: list[_Fit]
    time: _Mark
    spacing: _Mark


def _add_up(attempt: _Try, instructor: _Fit, vehicle: _Fit) -> tuple[float, str]:
    """The score, and a reason that joins the two Preferences worth most."""
    # In the order they read best: "Same instructor, your usual time".
    marks = instructor.mark, vehicle.mark, attempt.time, attempt.spacing, instructor.travel
    score = round(sum(mark.points for mark in marks), 2)  # Rounded so that ties are exact
    worded = [mark for mark in marks if mark.reason]
    best = sorted(worded, key=lambda mark: -mark.points)[:2]
    reasons = [mark.reason for mark in worded if mark in best]
    if not reasons:
        return score, "Meets all your needs"
    return score, ", ".join([reasons[0], *(r[0].lower() + r[1:] for r in reasons[1:])])
