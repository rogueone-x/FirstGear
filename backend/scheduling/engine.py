"""The scheduling engine: see docs/scheduling-engine.md.

It is given the school as plain objects and returns slots. It reads nothing, writes nothing and
tells nobody, so it has no Django imports.
"""

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo
from enum import StrEnum
from typing import NamedTuple

from config.school import PICKUP_BUFFER

OPENS = time(6)
CLOSES = time(20)
STEP = timedelta(minutes=15)
PAPERS = ("insurance", "rc", "puc", "permit")  # A late service doesn't block a vehicle


class Need(StrEnum):
    INSTRUCTOR_FREE = "INSTRUCTOR_FREE"
    VEHICLE_FREE = "VEHICLE_FREE"
    LEARNER_FREE = "LEARNER_FREE"
    ONE_A_DAY = "ONE_A_DAY"
    VEHICLE_TYPE = "VEHICLE_TYPE"
    VEHICLE_FIT = "VEHICLE_FIT"
    INSTRUCTOR_QUALIFIED = "INSTRUCTOR_QUALIFIED"
    INSTRUCTOR_ON_SHIFT = "INSTRUCTOR_ON_SHIFT"
    WOMAN_INSTRUCTOR = "WOMAN_INSTRUCTOR"
    LEARNER_AVAILABLE = "LEARNER_AVAILABLE"
    LICENCE_VALID = "LICENCE_VALID"
    # OPENING_HOURS has no check: no start outside them is ever generated.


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

    lesson_id: int
    learner_id: int
    instructor_id: int
    vehicle_id: int
    busy: Span  # Any pick-up included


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


@dataclass(frozen=True)
class Option:
    instructor: Instructor
    vehicle: Vehicle
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True)
class _Start:
    """One time to try. A pick-up makes `busy` start before the lesson does."""

    day: date
    lesson: Span
    busy: Span


def find_slots(request: Request, school: School) -> list[Option]:
    """Every slot that breaks no Need. Earliest first, then lowest instructor and vehicle id."""
    bookings = defaultdict(list)
    for booking in school.bookings:
        if booking.lesson_id != request.replacing:
            day = booking.busy.start.astimezone(school.tz).date()
            bookings["instructor", booking.instructor_id, day].append(booking.busy)
            bookings["vehicle", booking.vehicle_id, day].append(booking.busy)
            bookings["learner", booking.learner_id, day].append(booking.busy)

    def booked(role, id, start):
        return bookings.get((role, id, start.day), [])

    options = []
    for start in _starts(request, school):
        if any(
            _learner_breaks(request, start, booked("learner", request.learner.id, start), school.tz)
        ):
            continue
        vehicles = [
            vehicle
            for vehicle in school.vehicles
            if not any(
                _vehicle_breaks(request, start, vehicle, booked("vehicle", vehicle.id, start))
            )
        ]
        options += [
            Option(instructor, vehicle, *start.lesson)
            for instructor in school.instructors
            if not any(
                _instructor_breaks(
                    request,
                    start,
                    instructor,
                    booked("instructor", instructor.id, start),
                    school.tz,
                )
            )
            for vehicle in vehicles
        ]
    return options


def _starts(request: Request, school: School) -> Iterator[_Start]:
    """Every time within opening hours that nobody has to set off for in the past."""
    length = timedelta(minutes=request.minutes)
    buffer = PICKUP_BUFFER if request.has_pickup else timedelta()
    for offset in range((request.last_day - request.first_day).days + 1):
        day = request.first_day + timedelta(days=offset)
        start = datetime.combine(day, OPENS, school.tz)
        closes = datetime.combine(day, CLOSES, school.tz)
        while (end := start + length) <= closes:
            if start - buffer >= school.now:
                yield _Start(day, Span(start, end), Span(start - buffer, end))
            start += STEP


def _clashes(span: Span, others: list[Span]) -> bool:
    return any(span.overlaps(other) for other in others)


# Each of these gives the Needs that one part of a slot would break.


def _learner_breaks(
    request: Request, start: _Start, booked: list[Span], tz: tzinfo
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


def _vehicle_breaks(
    request: Request, start: _Start, vehicle: Vehicle, booked: list[Span]
) -> Iterator[Need]:
    if vehicle.type != request.vehicle_type:
        yield Need.VEHICLE_TYPE
    # A paper that was never recorded counts as missing, not as valid.
    if not vehicle.in_service or any(
        kind not in vehicle.papers or vehicle.papers[kind] < start.day for kind in PAPERS
    ):
        yield Need.VEHICLE_FIT
    if _clashes(start.busy, booked):
        yield Need.VEHICLE_FREE


def _instructor_breaks(
    request: Request, start: _Start, instructor: Instructor, booked: list[Span], tz: tzinfo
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
    return on_shift and not _clashes(busy, instructor.leave)
