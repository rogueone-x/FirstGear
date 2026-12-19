from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from common import clock
from instructors.models import Leave, Shift
from scheduling.models import Lesson, LessonStatus

IST = ZoneInfo("Asia/Kolkata")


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
                "phone": lesson.person.phone,
                "pickup_address": lesson.person.pickup_address or None
                if lesson.has_pickup
                else None,
            }
            for lesson in lessons
        ],
    }
