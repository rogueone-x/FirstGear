"""Read-only Day projection; every interval is on the selected local date."""

import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from fleet.models import Breakdown, Vehicle
from instructors.models import Instructor, Leave, Shift
from scheduling.models import PICKUP_BUFFER, Lesson, LessonStatus

IST = ZoneInfo("Asia/Kolkata")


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
        "lessons": [
            {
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
            for lesson in lessons
        ],
    }
