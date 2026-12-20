"""Scheduling inputs and read-only Day projection."""

import re
from dataclasses import replace
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from common import clock
from common.errors import ApiError, invalid, not_allowed, not_found
from common.models import VehicleType, VehicleWanted
from config.school import DRIVING_TEST_MINUTES
from fleet.models import Breakdown, Vehicle
from instructors.models import Instructor, Leave, Shift
from learners.models import Person
from learning.services import record_ratings
from licensing.services import current_licence
from scheduling import engine
from scheduling.models import (
    HOLDS_SLOT,
    PICKUP_BUFFER,
    UPCOMING,
    Lesson,
    LessonKind,
    LessonStatus,
)

IST = ZoneInfo("Asia/Kolkata")
TRIAL_MINUTES = {VehicleType.SCOOTER: 30, VehicleType.CAR: 45}


@transaction.atomic
def mark_lesson(lesson_id, instructor_id, status, note=None, *, ratings=()):
    lesson = get_object_or_404(Lesson.objects.select_for_update(), pk=lesson_id)
    if lesson.instructor_id != instructor_id:
        raise not_allowed()
    if lesson.status != LessonStatus.CONFIRMED:
        raise invalid("Only a confirmed lesson can be marked.")
    if lesson.starts_at > clock.now():
        raise invalid("The lesson has not started yet.")
    lesson.status = status
    lesson.uses_lesson = lesson.kind == LessonKind.COURSE
    fields = ["status", "uses_lesson"]
    if note is not None:
        lesson.note = note
        fields.append("note")
    lesson.save(update_fields=fields)
    if status == LessonStatus.COMPLETED:
        record_ratings(lesson, ratings)
    return lesson


def ref(record):
    return {"id": str(record.pk), "name": record.name}


def interval(start, end):
    return {"starts_at": start, "ends_at": end}


def overlap(start, end, day_start, day_end):
    start, end = max(start, day_start), min(end or day_end, day_end)
    return interval(start, end) if start < end else None


def vehicle_order(vehicle):
    match = re.fullmatch(r"(.*?)(\d+)", vehicle.name)
    return (vehicle.type, match.group(1) if match else vehicle.name, int(match.group(2)) if match else 0)


def lesson_details(lesson):
    """A lesson as Office sees it, on the day board and in a Recovery Plan."""
    return {
        "id": str(lesson.pk),
        "learner": ref(lesson.person),
        "instructor": ref(lesson.instructor),
        "vehicle": ref(lesson.vehicle),
        "kind": lesson.kind,
        "status": lesson.status,
        "starts_at": lesson.starts_at,
        "ends_at": lesson.ends_at,
        "pickup_starts_at": lesson.starts_at - PICKUP_BUFFER if lesson.has_pickup else None,
        "pickup_address": lesson.person.pickup_address or None if lesson.has_pickup else None,
        "note": lesson.note,
    }


def day_board(date, now):
    start = datetime.combine(date, time.min, IST)
    end = datetime.combine(date + timedelta(days=1), time.min, IST)
    vehicles = sorted(Vehicle.objects.all(), key=vehicle_order)
    instructors = list(Instructor.objects.all().order_by("name"))
    breakdowns = Breakdown.objects.filter(reported_at__lt=end).filter(
        returned_at__isnull=True
    ) | Breakdown.objects.filter(reported_at__lt=end, returned_at__gt=start)
    outages = {vehicle.pk: [] for vehicle in vehicles}
    for breakdown in breakdowns:
        slot = overlap(breakdown.reported_at, breakdown.returned_at, start, end)
        if slot:
            outages[breakdown.vehicle_id].append(slot)

    shifts = {instructor.pk: [] for instructor in instructors}
    for shift in Shift.objects.filter(weekday=date.weekday()):
        shift_start = datetime.combine(date, shift.start_time, IST)
        shift_end = datetime.combine(date, shift.end_time, IST)
        breaks = []
        if shift.break_start is not None and shift.break_end is not None:
            rest = overlap(
                datetime.combine(date, shift.break_start, IST),
                datetime.combine(date, shift.break_end, IST),
                shift_start,
                shift_end,
            )
            if rest:
                breaks.append(rest)
        shifts[shift.instructor_id].append({**interval(shift_start, shift_end), "breaks": breaks})

    leave = {instructor.pk: [] for instructor in instructors}
    for absence in Leave.objects.filter(starts_at__lt=end, ends_at__gt=start):
        leave[absence.instructor_id].append(
            overlap(absence.starts_at, absence.ends_at, start, end)
        )

    # Include a pick-up that begins before midnight, even when the lesson starts on this date.
    lessons = (
        Lesson.objects.filter(starts_at__lt=end, ends_at__gt=start - PICKUP_BUFFER)
        .without_expired_drafts(now)
        .exclude(status__in=[LessonStatus.CANCELLED_BY_LEARNER, LessonStatus.CANCELLED_BY_SCHOOL])
        .select_related("person", "instructor", "vehicle")
        .order_by("starts_at", "pk")
    )
    return {
        "date": date,
        "now": now,
        "vehicles": [
            {
                **ref(vehicle),
                "type": vehicle.type,
                "out_of_service": bool(outages[vehicle.pk]),
                "outages": outages[vehicle.pk],
            }
            for vehicle in vehicles
        ],
        "instructors": [
            {**ref(instructor), "shifts": shifts[instructor.pk], "leave": leave[instructor.pk]}
            for instructor in instructors
        ],
        "lessons": [lesson_details(lesson) for lesson in lessons],
    }


def free_times(learner_id, first_day, last_day, replacing=None, near=None, *, kind=LessonKind.COURSE,
               vehicle_type=None):
    """The times a learner can have, best first, or the closest to it.

    Each time is offered once for each instructor who is free. Vehicles of one type are much
    alike to a learner, so only the best free one is named.
    """
    now = clock.now()
    first_day = max(first_day, timezone.localtime(now).date())
    if kind == LessonKind.TRIAL:
        person = get_object_or_404(Person, pk=learner_id)
        request = trial_request(person, first_day, last_day, near, vehicle_type=vehicle_type)
    else:
        request = build_request(learner_id, first_day, last_day, replacing, near)
        if kind == LessonKind.EXTRA:
            from scheduling.lessons import course_counts, require_extra

            person = get_object_or_404(Person, pk=learner_id)
            require_extra(course_counts(active_enrolment(person), now)[1])
    school = load_school(first_day, last_day, now=now)
    options, closest = engine.find_slots(request, school)
    offered = {}
    for option in options:
        offered.setdefault((option.starts_at, option.instructor.id), option)
    return engine.Slots(list(offered.values()), closest)


def build_request(learner_id, first_day, last_day, replacing=None, near=None):
    """What to search for: the learner's current course, or the lesson being moved as it is."""
    person = get_object_or_404(Person, pk=learner_id)
    if replacing is None:
        enrolment = active_enrolment(person)
        if enrolment is None:
            raise not_found()
        return course_request(person, enrolment, first_day, last_day, near)
    lesson = get_object_or_404(
        person.lessons.without_expired_drafts(clock.now()).select_related(
            "enrolment__course", "vehicle", "draft"
        ),
        pk=replacing,
        status__in=UPCOMING,
    )
    return replacement_request(lesson, first_day, last_day, near)


def replacement_request(lesson, first_day, last_day, near=None):
    enrolment = lesson.enrolment
    hold = lesson.draft if lesson.status == LessonStatus.DRAFTED else None
    return engine.Request(
        learner=(
            _trial_learner(lesson.person, lesson.pk)
            if lesson.kind == LessonKind.TRIAL
            else _learner(lesson.person, enrolment, lesson.pk)
        ),
        vehicle_type=lesson.vehicle.type,
        licence_kind="full" if enrolment and enrolment.course.is_refresher else "learners",
        minutes=(lesson.ends_at - lesson.starts_at) // timedelta(minutes=1),
        has_pickup=lesson.has_pickup,
        first_day=first_day,
        last_day=last_day,
        replacing=lesson.pk,
        near=near,
        ideal_day=timezone.localtime(lesson.starts_at).date(),
        not_before=hold.expires_at if hold else None,
    )


def _ideal_day(learner, enrolment):
    """Where the next lesson falls when those still to schedule are spread up to the deadline."""
    today = timezone.localtime(clock.now()).date()
    deadline = engine.deadline(learner, today)
    if deadline is None or enrolment.course.is_refresher:
        return None
    upcoming = enrolment.lessons.without_expired_drafts(clock.now()).filter(
        kind=LessonKind.COURSE,
        status__in=UPCOMING,
        starts_at__gt=clock.now(),
    ).order_by("starts_at")
    to_schedule = enrolment.lessons_left - len(upcoming)
    if to_schedule <= 0:
        return None
    latest = timezone.localtime(upcoming[len(upcoming) - 1].starts_at).date() if upcoming else today
    target = deadline - timedelta(days=1)
    return latest + timedelta(days=max(1, (target - latest).days // to_schedule))


def active_enrolment(person):
    return (
        person.enrolments.filter(completed_at=None)
        .select_related("course")
        .order_by("-created_at", "-id")
        .first()
    )


def course_request(person, enrolment, first_day, last_day, near=None):
    learner = _learner(person, enrolment)
    return engine.Request(
        learner=learner,
        vehicle_type=enrolment.course.vehicle_type,
        licence_kind="full" if enrolment.course.is_refresher else "learners",
        minutes=enrolment.course.lesson_minutes,
        has_pickup=bool(person.pickup_address),
        first_day=first_day,
        last_day=last_day,
        near=near,
        ideal_day=_ideal_day(learner, enrolment),
    )


def chosen_trial_type(person, vehicle_id):
    """For someone who wants both, the vehicle Office picked says which kind the trial is for."""
    if person.wants != VehicleWanted.BOTH:
        return None
    return Vehicle.objects.filter(pk=vehicle_id).values_list("type", flat=True).first()


def _trial_type(person, asked):
    if person.wants == VehicleWanted.BOTH:
        if asked is None:
            raise invalid("Choose a car or a scooter for the Trial Lesson.", field="vehicle_type")
        return asked
    if person.wants not in TRIAL_MINUTES:
        raise invalid("Record the vehicle wanted before booking a Trial Lesson.")
    if asked not in (None, person.wants):
        raise invalid("They asked to learn the other vehicle.", field="vehicle_type")
    return person.wants


def trial_request(person, first_day, last_day, near=None, *, vehicle_type=None):
    if person.lessons.filter(kind=LessonKind.TRIAL).exists():
        raise ApiError(409, "ALREADY_EXISTS", "A Trial Lesson is already on this person's record.")
    if person.enrolments.exists():
        raise invalid("Only an Enquiry can book a Trial Lesson.")
    vehicle_type = _trial_type(person, vehicle_type)
    return engine.Request(
        learner=_trial_learner(person),
        vehicle_type=vehicle_type,
        licence_kind="learners",
        minutes=TRIAL_MINUTES[vehicle_type],
        has_pickup=bool(person.pickup_address),
        first_day=first_day,
        last_day=last_day,
        near=near,
    )


def _trial_learner(person, replacing=None):
    # Use the same recorded licence as the booking guard and the Office licence screen.
    licence = current_licence(person, refresher=False)
    licences = [engine.Licence(licence.kind, licence.issued_on, licence.expires_on)] if licence else []
    return replace(_learner(person, None, replacing), licences=licences)


def test_request(person, enrolment, day, starts_at, *, adding_test_reservation=None):
    return engine.Request(
        learner=_learner(person, enrolment, adding_test_reservation=adding_test_reservation),
        vehicle_type="car",
        licence_kind="learners",
        minutes=DRIVING_TEST_MINUTES,
        has_pickup=False,
        first_day=day,
        last_day=day,
        fixed_start=starts_at,
    )


def load_school(first_day, last_day, *, now=None):
    """A snapshot of everything the engine needs to know to fill these days."""
    tz = timezone.get_current_timezone()
    now = now or clock.now()
    window = engine.Span(
        datetime.combine(first_day, time.min, tz), datetime.combine(last_day, time.max, tz)
    )
    lessons = Lesson.objects.without_expired_drafts(now).filter(
        status__in=HOLDS_SLOT, starts_at__lte=window.end, ends_at__gte=window.start
    ).select_related("person")
    instructors = Instructor.objects.order_by("id").prefetch_related("shifts", "leave")
    vehicles = Vehicle.objects.order_by("id").prefetch_related("due_dates", "breakdowns")
    return engine.School(
        now=now,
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
                pickup_area=row.person.pickup_area if row.has_pickup else "",
            )
            for row in lessons
        ],
    )


def past_practice(person, now):
    return (
        person.lessons.filter(
            status__in=[LessonStatus.CONFIRMED, LessonStatus.COMPLETED], starts_at__lt=now
        )
        .exclude(kind=LessonKind.TEST)
        .order_by("-starts_at", "-pk")
    )


def _learner(person, enrolment, replacing=None, *, adding_test_reservation=None):
    def hours(kind):
        return [
            engine.WeeklyHours(row.weekday, row.from_time, row.to_time)
            for row in person.availability.filter(kind=kind)
        ]

    now = clock.now()
    past_lessons = list(past_practice(person, now).exclude(pk=replacing))
    last_lesson = past_lessons[0] if past_lessons else None
    tests = list(person.rto_tests.filter(kind="driving"))
    today = timezone.localtime(now).date()
    return engine.Learner(
        id=person.id,
        woman_instructor_must=person.woman_instructor_must,
        cant=hours("cant"),
        prefer=hours("prefer"),
        pickup_area=person.pickup_area,
        last_instructor_id=last_lesson and last_lesson.instructor_id,
        last_vehicle_id=last_lesson and last_lesson.vehicle_id,
        lessons_left=max(0, enrolment.lessons_left) if enrolment else 0,
        lesson_days=frozenset(timezone.localtime(lesson.starts_at).date() for lesson in past_lessons),
        licences=[
            engine.Licence(row.kind, row.issued_on, row.expires_on) for row in person.licences.all()
        ],
        # Not left to the bookings: the test still stands if the lesson reserving its car doesn't.
        test_days=frozenset(
            test.test_on
            for test in tests
            if test.pk != adding_test_reservation
            and (replacing is None or test.lesson_id != replacing)
        ),
        booked_test=min(
            (test.test_on for test in tests if test.result == "pending" and test.test_on >= today),
            default=None,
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
