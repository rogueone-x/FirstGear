"""Office instructor edits and their effect on confirmed lessons."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.shortcuts import get_object_or_404

from common import clock
from instructors.models import Instructor, Leave, Shift
from learning.services import lesson_skills, with_handover
from scheduling import engine
from scheduling.models import UPCOMING, Lesson, LessonKind, LessonStatus
from scheduling.services import _instructor, ref

IST = ZoneInfo("Asia/Kolkata")


def month_bounds(month):
    year, number = map(int, month.split("-"))
    start = datetime.combine(date(year, number, 1), time.min, IST)
    next_month = date(year + (number == 12), number % 12 + 1, 1)
    return start, datetime.combine(next_month, time.min, IST)


def hours(instructor, month):
    start, end = month_bounds(month)
    return {"month": month, **teaching_hours(instructor, start, end)}


def teaching_hours(instructor, start, end):
    lessons = (
        Lesson.objects.filter(
            instructor=instructor, status=LessonStatus.COMPLETED,
            starts_at__lt=end, ends_at__gt=start,
        )
        .exclude(kind=LessonKind.TEST)
        .select_related("person")
        .order_by("starts_at", "pk")
    )
    rows = [
        {
            "id": str(lesson.pk),
            "learner": ref(lesson.person),
            "starts_at": lesson.starts_at,
            "ends_at": lesson.ends_at,
            "minutes": int((min(lesson.ends_at, end) - max(lesson.starts_at, start)).total_seconds() // 60),
        }
        for lesson in lessons
    ]
    minutes = sum(row["minutes"] for row in rows)
    return {
        "instructor": ref(instructor),
        "hourly_rate_paise": instructor.hourly_rate_paise,
        "completed_lessons": len(rows),
        "minutes": minutes,
        "pay_paise": (minutes * instructor.hourly_rate_paise + 30) // 60,
        "lessons": rows,
    }


def period_pay(start, end):
    for instructor in Instructor.objects.order_by("name", "pk"):
        row = teaching_hours(instructor, start, end)
        yield {"name": instructor.name, "minutes": row["minutes"], "pay_paise": row["pay_paise"]}


def all_hours(month):
    return {
        "month": month,
        "instructors": [hours(instructor, month) for instructor in Instructor.objects.order_by("name", "pk")],
    }


def next_working_day(instructor_id, today):
    """The next date with a shift that isn't entirely covered by leave."""
    shifts = list(Shift.objects.filter(instructor_id=instructor_id))
    until = today + timedelta(days=366)
    leave = list(
        Leave.objects.filter(
            instructor_id=instructor_id,
            starts_at__lt=datetime.combine(until + timedelta(days=1), time.min, IST),
            ends_at__gt=datetime.combine(today + timedelta(days=1), time.min, IST),
        ).order_by("starts_at")
    )
    for day_offset in range(1, 367):
        day = today + timedelta(days=day_offset)
        for shift in shifts:
            if shift.weekday != day.weekday():
                continue
            start = datetime.combine(day, shift.start_time, IST)
            end = datetime.combine(day, shift.end_time, IST)
            for absence in leave:
                if absence.ends_at <= start:
                    continue
                if absence.starts_at > start:
                    break
                start = max(start, absence.ends_at)
                if start >= end:
                    break
            if start < end:
                return day
    return None


def today(instructor_id):
    now = clock.now()
    date = now.astimezone(IST).date()
    start = datetime.combine(date, time.min, IST)
    end = datetime.combine(date + timedelta(days=1), time.min, IST)
    lessons = (
        Lesson.objects.filter(
            instructor_id=instructor_id,
            starts_at__gte=start,
            starts_at__lt=end,
            status__in=[LessonStatus.CONFIRMED, LessonStatus.COMPLETED, LessonStatus.NO_SHOW],
        )
        .select_related("person", "vehicle")
        .order_by("starts_at", "pk")
    )
    lessons = with_handover(lessons)
    skills = lesson_skills(lessons)
    return {
        "date": date,
        "now": now,
        "next_working_day": next_working_day(instructor_id, date),
        "lessons": [
            {
                "id": str(lesson.pk),
                "learner": {"id": str(lesson.person_id), "name": lesson.person.name},
                "vehicle": {"id": str(lesson.vehicle_id), "name": lesson.vehicle.name},
                "starts_at": lesson.starts_at,
                "ends_at": lesson.ends_at,
                "status": lesson.status,
                "kind": lesson.kind,
                "changed_by_school": lesson.changed_by_school,
                "phone": lesson.person.phone,
                "skills": skills[lesson.pk],
                "new_to_you": lesson.new_to_you,
                "last_note": lesson.last_note,
                "pickup_address": lesson.person.pickup_address or None
                if lesson.has_pickup
                else None,
            }
            for lesson in lessons
        ],
    }


def _lessons(instructor):
    return (
        Lesson.objects.filter(instructor=instructor, status=LessonStatus.CONFIRMED)
        .select_related("person", "vehicle")
        .order_by("starts_at", "pk")
    )


def _today_lessons(instructor, start, end):
    return (
        Lesson.objects.filter(instructor=instructor, starts_at__lt=end, ends_at__gt=start)
        .exclude(
            status__in=[LessonStatus.CANCELLED_BY_LEARNER, LessonStatus.CANCELLED_BY_SCHOOL]
        )
        .select_related("person")
        .order_by("starts_at", "pk")
    )


def lesson_ref(lesson):
    return {
        "id": str(lesson.pk),
        "learner": ref(lesson.person),
        "starts_at": lesson.starts_at,
        "ends_at": lesson.ends_at,
    }


def lessons_during(leave):
    """The instructor's lessons that may still take place, though the leave overlaps them."""
    return leave.instructor.lessons.filter(
        status__in=UPCOMING, busy__overlap=(leave.starts_at, leave.ends_at)
    )


def affected(instructor):
    """Confirmed lessons that clash with any of the instructor's shifts, breaks, leave or types."""
    schedule = _instructor(instructor)
    return [
        lesson_ref(lesson)
        for lesson in _lessons(instructor)
        if lesson.vehicle.type not in schedule.vehicle_types
        or not engine.instructor_on_shift(
            schedule, engine.Span(lesson.busy.lower, lesson.busy.upper), IST
        )
    ]


def detail(instructor, *, affected_lessons=()):
    now = clock.now()
    today = now.astimezone(IST).date()
    busy_now = engine.Span(now, now + timedelta(microseconds=1))
    day_start = datetime.combine(today, time.min, IST)
    day_end = day_start + timedelta(days=1)
    return {
        "id": str(instructor.pk),
        "name": instructor.name,
        "phone": instructor.phone,
        "is_woman": instructor.is_woman,
        "vehicle_types": instructor.vehicle_types,
        "hourly_rate_paise": instructor.hourly_rate_paise,
        "on_shift_now": engine.instructor_on_shift(_instructor(instructor), busy_now, IST),
        "todays_lessons": [
            lesson_ref(lesson)
            for lesson in _today_lessons(instructor, day_start, day_end)
        ],
        "shifts": list(
            instructor.shifts.order_by("weekday", "start_time", "pk").values(
                "id", "weekday", "start_time", "end_time", "break_start", "break_end"
            )
        ),
        "leave": list(
            instructor.leave.order_by("starts_at", "pk").values(
                "id", "starts_at", "ends_at", "reason"
            )
        ),
        "affected_lessons": affected_lessons,
    }


def with_affected(instructor):
    return detail(instructor, affected_lessons=affected(instructor))


def list_instructors():
    return [detail(row) for row in Instructor.objects.order_by("name", "pk")]


def hold_all_availability():
    """Until the transaction ends, nobody's shifts or leave can change."""
    list(Instructor.objects.order_by("pk").select_for_update(no_key=True).values_list("pk"))


@transaction.atomic
def save_instructor(data, instructor_id=None):
    if instructor_id is None:
        instructor = Instructor()
    else:
        instructor = get_object_or_404(
            Instructor.objects.select_for_update(), pk=instructor_id
        )
    for field in ("name", "phone", "is_woman", "vehicle_types", "hourly_rate_paise"):
        if field in data:
            setattr(instructor, field, data[field])
    instructor.save()
    if "shifts" in data:
        instructor.shifts.all().delete()
        Shift.objects.bulk_create(
            [Shift(instructor=instructor, **shift) for shift in data["shifts"]]
        )
    return detail(instructor, affected_lessons=affected(instructor))


@transaction.atomic
def add_leave(instructor_id, data):
    instructor = get_object_or_404(
        Instructor.objects.select_for_update(), pk=instructor_id
    )
    return Leave.objects.create(instructor=instructor, **data)


def hold_leave(instructor_id, leave_id):
    """One instructor's recorded leave, held until the transaction ends."""
    get_object_or_404(Instructor.objects.select_for_update(), pk=instructor_id)
    return get_object_or_404(
        Leave.objects.select_related("instructor"), pk=leave_id, instructor_id=instructor_id
    )


@transaction.atomic
def update_leave(instructor_id, leave_id, data):
    instructor = get_object_or_404(
        Instructor.objects.select_for_update(), pk=instructor_id
    )
    absence = get_object_or_404(Leave, pk=leave_id, instructor=instructor)
    for field in ("starts_at", "ends_at", "reason"):
        if field in data:
            setattr(absence, field, data[field])
    absence.save()
    return absence
