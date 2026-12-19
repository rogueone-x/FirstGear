"""Lesson booking, cancellation, and the projections learners see."""

from datetime import timedelta

from django.db import IntegrityError, connection, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404

from common import clock
from common.errors import ApiError, invalid, not_allowed, not_found
from learners.models import Person
from scheduling import engine, services
from scheduling.models import Lesson, LessonChange, LessonKind, LessonStatus

CUTOFF = timedelta(hours=3)
OVERLAP_CONSTRAINTS = ("no_instructor_overlap", "no_vehicle_overlap", "no_person_overlap")
BOOKING_LOCK = 1


class SlotTaken(Exception):
    pass


def lock_days(days):
    """Let nobody else book on these dates until the transaction ends."""
    with connection.cursor() as cursor:
        for day in sorted(set(days)):  # Always in the same order, so that nobody deadlocks
            # Namespace the key so other advisory locks can't accidentally share it.
            cursor.execute("SELECT pg_advisory_xact_lock(%s, %s)", [BOOKING_LOCK, day.toordinal()])


@transaction.atomic
def release_expired_drafts(now):
    """Delete expired reservations before taking other scheduling locks."""
    expired = list(
        Lesson.objects.expired_drafts(now).order_by("pk")
        .select_for_update(of=("self",)).values_list("pk", flat=True)
    )
    _, deleted = Lesson.objects.filter(pk__in=expired).delete()
    return deleted.get(Lesson._meta.label, 0)


def move_by_school(lesson, option, user, reason):
    """Move a lesson for the school, and record it. The caller locks and checks the new slot."""
    move_lesson(lesson, option, user, reason, by_school=True)


def move_lesson(lesson, option, user, reason, *, by_school=False):
    LessonChange.objects.create(
        lesson=lesson,
        old_instructor_id=lesson.instructor_id,
        new_instructor_id=option.instructor.id,
        old_vehicle_id=lesson.vehicle_id,
        new_vehicle_id=option.vehicle.id,
        old_starts_at=lesson.starts_at,
        new_starts_at=option.starts_at,
        changed_by=user,
        reason=reason,
    )
    lesson.instructor_id, lesson.vehicle_id = option.instructor.id, option.vehicle.id
    lesson.starts_at, lesson.ends_at = option.starts_at, option.ends_at
    lesson.changed_by_school = lesson.changed_by_school or by_school
    lesson.save(
        update_fields=["instructor", "vehicle", "starts_at", "ends_at", "changed_by_school"]
    )


def course_counts(enrolment, now):
    if enrolment is None:
        return 0, None
    counts = enrolment.lessons.without_expired_drafts(now).filter(kind=LessonKind.COURSE).aggregate(
        used=Count("id", filter=Q(uses_lesson=True)),
        reserved=Count(
            "id",
            filter=Q(
                uses_lesson=False,
                starts_at__gte=now,
                status__in=[LessonStatus.DRAFTED, LessonStatus.CONFIRMED],
            ),
        ),
    )
    left = max(0, enrolment.included_lessons - counts["used"])
    return left, max(0, left - counts["reserved"])


def book_course_lesson(learner_id, instructor_id, vehicle_id, starts_at):
    day = starts_at.astimezone(services.IST).date()
    now = clock.now()
    release_expired_drafts(now)
    try:
        with transaction.atomic():
            # Serialize this learner's allowance across dates, then the day's timetable.
            person = get_object_or_404(Person.objects.select_for_update(), pk=learner_id)
            # A valid slot, including any pick-up, always fits on its local date.
            lock_days([day])
            enrolment = services.active_enrolment(person)
            if enrolment is None:
                raise not_found()
            request = services.course_request(person, enrolment, day, day)
            school = services.load_school(day, day)
            left, still_to_schedule = course_counts(enrolment, school.now)
            if not still_to_schedule:
                raise ApiError(
                    409, "NO_LESSONS_LEFT", "You have no course lessons left to schedule."
                )
            if not engine.has_valid_licence(request, day):
                raise ApiError(
                    409, "NEEDS_LICENCE", "You need a valid licence to book for this date."
                )
            option = engine.check_slot(
                engine.Slot(request, instructor_id, vehicle_id, starts_at), school
            )
            if option is None:
                raise SlotTaken()
            lesson = Lesson.objects.create(
                person=person,
                enrolment=enrolment,
                instructor_id=instructor_id,
                vehicle_id=vehicle_id,
                kind=LessonKind.COURSE,
                status=LessonStatus.CONFIRMED,
                starts_at=option.starts_at,
                ends_at=option.ends_at,
                has_pickup=request.has_pickup,
            )
            return lesson_data(lesson, school.now, enrolment.included_lessons - left + 1)
    except IntegrityError as exc:
        if not is_overlap(exc):
            raise
        raise SlotTaken() from exc


def is_overlap(error):
    diag = getattr(error.__cause__, "diag", None)
    return getattr(diag, "constraint_name", None) in OVERLAP_CONSTRAINTS


def _can_cancel(lesson, now):
    return lesson.status == LessonStatus.CONFIRMED and lesson.starts_at > now


def _cancel_uses_lesson(lesson, now):
    return (
        _can_cancel(lesson, now)
        and now > lesson.starts_at - CUTOFF
        and not lesson.changed_by_school
        and lesson.kind == LessonKind.COURSE
    )


@transaction.atomic
def cancel_lesson(lesson_id, *, learner_id, expected_uses_lesson=None):
    lesson = get_object_or_404(Lesson.objects.select_for_update(), pk=lesson_id)
    if learner_id is not None and lesson.person_id != learner_id:
        raise not_allowed()
    now = clock.now()
    if not _can_cancel(lesson, now):
        raise invalid("Only an upcoming confirmed lesson can be cancelled.")
    uses_lesson = learner_id is not None and _cancel_uses_lesson(lesson, now)
    if expected_uses_lesson is not None and expected_uses_lesson != uses_lesson:
        raise ApiError(
            409,
            "CANCELLATION_CHANGED",
            "The cancellation consequence changed. Review it before confirming again.",
        )
    lesson.status = (
        LessonStatus.CANCELLED_BY_SCHOOL
        if learner_id is None
        else LessonStatus.CANCELLED_BY_LEARNER
    )
    lesson.uses_lesson = uses_lesson
    lesson.save(update_fields=["status", "uses_lesson"])
    return lesson


def lesson_data(lesson, now, number):
    before_start = _can_cancel(lesson, now)
    after_cutoff = now > lesson.starts_at - CUTOFF
    return {
        "id": str(lesson.pk),
        "kind": lesson.kind,
        "status": lesson.status,
        "learner": services.ref(lesson.person),
        "instructor": services.ref(lesson.instructor),
        "vehicle": services.ref(lesson.vehicle),
        "starts_at": lesson.starts_at,
        "ends_at": lesson.ends_at,
        "pickup_address": (lesson.person.pickup_address or None) if lesson.has_pickup else None,
        "number": number,
        "can_move": (
            (before_start or (lesson.status == LessonStatus.DRAFTED and lesson.starts_at > now))
            and (lesson.changed_by_school or not after_cutoff)
        ),
        "can_cancel": before_start,
        "cancel_uses_lesson": _cancel_uses_lesson(lesson, now),
        "changed_by_school": lesson.changed_by_school,
    }


def learner_schedule(person, now):
    enrolment = services.active_enrolment(person)
    left, still_to_schedule = course_counts(enrolment, now)
    upcoming, past = [], []
    lessons = (
        person.lessons.exclude(status=LessonStatus.DRAFTED)
        .select_related("person", "instructor", "vehicle")
        .order_by("starts_at", "pk")
    )
    for lesson in lessons:
        if lesson.status == LessonStatus.CONFIRMED and lesson.starts_at >= now:
            upcoming.append(lesson_data(lesson, now, _next_number(lesson, enrolment, left)))
        else:
            past.append(lesson_data(lesson, now, None))
    return {
        "upcoming": upcoming,
        "past": past[::-1],
        "today": now.astimezone(services.IST).date(),
        "still_to_schedule": still_to_schedule,
    }


def learner_home(person, now):
    enrolment = services.active_enrolment(person)
    left, _ = course_counts(enrolment, now)
    next_lesson = (
        person.lessons.filter(status=LessonStatus.CONFIRMED, starts_at__gte=now)
        .select_related("person", "instructor", "vehicle")
        .order_by("starts_at", "pk")
        .first()
    )
    return {
        "next_lesson": (
            lesson_data(next_lesson, now, _next_number(next_lesson, enrolment, left))
            if next_lesson
            else None
        ),
        "lessons_left": left,
    }


def _next_number(lesson, enrolment, left):
    if left and lesson.enrolment_id == enrolment.pk and lesson.kind == LessonKind.COURSE:
        return enrolment.included_lessons - left + 1
    return None
