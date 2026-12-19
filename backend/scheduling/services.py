from datetime import datetime, time, timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone

from common import clock
from common.errors import not_found
from fleet.models import Vehicle
from instructors.models import Instructor
from learners.models import Person
from scheduling import engine
from scheduling.models import HOLDS_SLOT, Lesson, LessonStatus


def free_times(learner_id, first_day, last_day, replacing=None):
    """The times a learner can have, each offered once for each instructor who is free.

    Vehicles of one type are alike to a learner, so only the first free one is named.
    Once options are ranked, this must keep the best vehicle, not the first.
    """
    first_day = max(first_day, timezone.localtime(clock.now()).date())
    request = build_request(learner_id, first_day, last_day, replacing)
    school = load_school(first_day, last_day)
    offered = {}
    for option in engine.find_slots(request, school):
        offered.setdefault((option.starts_at, option.instructor.id), option)
    return list(offered.values())


def build_request(learner_id, first_day, last_day, replacing=None):
    """What to search for: the learner's current course, or the lesson being moved as it is."""
    person = get_object_or_404(Person, pk=learner_id)
    if replacing is None:
        enrolment = (
            person.enrolments.filter(completed_at=None)
            .select_related("course")
            .order_by("-created_at", "-id")
            .first()
        )
        if enrolment is None:
            raise not_found()
        vehicle_type = enrolment.course.vehicle_type
        minutes = enrolment.course.lesson_minutes
        has_pickup = bool(person.pickup_address)
    else:
        lesson = get_object_or_404(
            person.lessons.select_related("enrolment__course", "vehicle"),
            pk=replacing,
            status__in=[LessonStatus.DRAFTED, LessonStatus.CONFIRMED],
        )
        enrolment = lesson.enrolment
        vehicle_type = lesson.vehicle.type
        minutes = (lesson.ends_at - lesson.starts_at) // timedelta(minutes=1)
        has_pickup = lesson.has_pickup
    return engine.Request(
        learner=_learner(person, replacing),
        vehicle_type=vehicle_type,
        licence_kind="full" if enrolment and enrolment.course.is_refresher else "learners",
        minutes=minutes,
        has_pickup=has_pickup,
        first_day=first_day,
        last_day=last_day,
        replacing=replacing,
    )


def load_school(first_day, last_day):
    """A snapshot of everything the engine needs to know to fill these days."""
    tz = timezone.get_current_timezone()
    window = engine.Span(
        datetime.combine(first_day, time.min, tz), datetime.combine(last_day, time.max, tz)
    )
    lessons = Lesson.objects.filter(
        status__in=HOLDS_SLOT, starts_at__lte=window.end, ends_at__gte=window.start
    )
    instructors = Instructor.objects.order_by("id").prefetch_related("shifts", "leave")
    vehicles = Vehicle.objects.order_by("id").prefetch_related("due_dates", "breakdowns")
    return engine.School(
        now=clock.now(),
        tz=tz,
        instructors=[_instructor(row) for row in instructors],
        vehicles=[_vehicle(row) for row in vehicles],
        bookings=[
            engine.Booking(
                lesson_id=row.id,
                learner_id=row.person_id,
                instructor_id=row.instructor_id,
                vehicle_id=row.vehicle_id,
                busy=engine.Span(row.busy.lower, row.busy.upper),
            )
            for row in lessons
        ],
    )


def _learner(person, replacing):
    return engine.Learner(
        id=person.id,
        woman_instructor_must=person.woman_instructor_must,
        cant=[
            engine.WeeklyHours(row.weekday, row.from_time, row.to_time)
            for row in person.availability.filter(kind="cant")
        ],
        licences=[
            engine.Licence(row.kind, row.issued_on, row.expires_on) for row in person.licences.all()
        ],
        # Not left to the bookings: the test still stands if the lesson reserving its car doesn't.
        test_days=frozenset(
            test.test_on
            for test in person.rto_tests.filter(kind="driving")
            if replacing is None or test.lesson_id != replacing
        ),
    )


def _instructor(row):
    def shift(hours):
        rest = None
        if hours.break_start and hours.break_end:
            rest = engine.WeeklyHours(hours.weekday, hours.break_start, hours.break_end)
        return engine.Shift(
            engine.WeeklyHours(hours.weekday, hours.start_time, hours.end_time), rest
        )

    return engine.Instructor(
        id=row.id,
        name=row.name,
        is_woman=row.is_woman,
        vehicle_types=frozenset(row.vehicle_types),
        shifts=[shift(hours) for hours in row.shifts.all()],
        leave=[engine.Span(leave.starts_at, leave.ends_at) for leave in row.leave.all()],
    )


def _vehicle(row):
    papers = {}
    for paper in row.due_dates.all():
        papers[paper.kind] = max(paper.due_on, papers.get(paper.kind, paper.due_on))
    return engine.Vehicle(
        id=row.id,
        name=row.name,
        type=row.type,
        in_service=all(breakdown.returned_at for breakdown in row.breakdowns.all()),
        papers=papers,
    )
