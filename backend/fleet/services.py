"""Office vehicle records, lesson history, and taking vehicles out of service and back."""

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from common import clock
from config.school import PICKUP_BUFFER
from fleet.models import Fine, Vehicle, VehicleDueDate, VehicleExpense
from scheduling.models import Lesson, LessonStatus

KINDS = tuple(VehicleDueDate.Kind.values)
ACTIVE = [LessonStatus.DRAFTED, LessonStatus.CONFIRMED]
VISIBLE = [*ACTIVE, LessonStatus.COMPLETED, LessonStatus.NO_SHOW]


def latest_dates(vehicle):
    dates = dict.fromkeys(KINDS)
    for record in vehicle.due_dates.all():
        current = dates[record.kind]
        if current is None or current < record.due_on:
            dates[record.kind] = record.due_on
    return dates


def lesson_ref(lesson):
    return {
        "id": str(lesson.pk),
        "learner": {"id": str(lesson.person_id), "name": lesson.person.name},
        "instructor": {"id": str(lesson.instructor_id), "name": lesson.instructor.name},
        "starts_at": lesson.starts_at,
        "ends_at": lesson.ends_at,
    }


def fine_lesson(lesson):
    if lesson is None:
        return None
    return {
        **lesson_ref(lesson),
        "pickup_starts_at": lesson.starts_at - PICKUP_BUFFER if lesson.has_pickup else None,
    }


def suggested_lesson(fine):
    if fine.confirmed_at is not None:
        return None
    return (
        Lesson.objects.filter(vehicle_id=fine.vehicle_id, status__in=VISIBLE, busy__contains=fine.happened_at)
        .without_expired_drafts(clock.now())
        .select_related("person", "instructor")
        .order_by("starts_at", "pk")
        .first()
    )


def fine_detail(fine):
    lesson = fine.lesson
    return {
        "id": str(fine.pk),
        "vehicle": {"id": str(fine.vehicle_id), "name": fine.vehicle.name},
        "happened_at": fine.happened_at,
        "amount_paise": fine.amount_paise,
        "reason": fine.reason,
        "suggested_lesson": fine_lesson(suggested_lesson(fine)),
        "lesson": fine_lesson(lesson),
        "responsible_note": fine.responsible_note,
        "confirmed_at": fine.confirmed_at,
    }


def record_fine(values):
    get_object_or_404(Vehicle, pk=values["vehicle_id"])
    return fine_detail(Fine.objects.create(**values))


@transaction.atomic
def confirm_fine(fine_id, *, lesson_id=None, responsible_note=""):
    fine = get_object_or_404(Fine.objects.select_for_update(), pk=fine_id)
    if fine.confirmed_at is not None:
        raise ValidationError({"lesson_id": "This fine has already been confirmed."})
    lesson = None
    if lesson_id is not None:
        lesson = get_object_or_404(
            Lesson.objects.select_related("person", "instructor"),
            pk=lesson_id, vehicle_id=fine.vehicle_id, status__in=VISIBLE,
        )
    fine.lesson = lesson
    fine.responsible_note = responsible_note.strip()
    fine.confirmed_at = clock.now()
    fine.save(update_fields=["lesson", "responsible_note", "confirmed_at"])
    return fine_detail(fine)


def detail(vehicle):
    dates = latest_dates(vehicle)
    today = timezone.localtime(clock.now()).date()
    lessons = (
        Lesson.objects.filter(vehicle=vehicle, status__in=VISIBLE)
        .select_related("person", "instructor")
        .order_by("-starts_at", "-pk")
    )
    expenses = list(vehicle.expenses.order_by("-spent_on", "-pk"))
    breakdowns = list(vehicle.breakdowns.select_related("recovery_plan").order_by("-reported_at", "-pk"))
    fines = (
        vehicle.fines.select_related("vehicle", "lesson__person", "lesson__instructor")
        .order_by("-happened_at", "-pk")
    )
    out_of_service = any(breakdown.returned_at is None for breakdown in breakdowns)
    return {
        "id": str(vehicle.pk),
        "name": vehicle.name,
        "type": vehicle.type,
        "model": vehicle.model,
        "registration": vehicle.registration,
        "due_dates": dates,
        "out_of_service": out_of_service,
        "next_due": min((value for value in dates.values() if value is not None), default=None),
        "lessons": [lesson_ref(lesson) for lesson in lessons],
        "affected_lessons": _cannot_take(vehicle, dates, out_of_service),
        "expenses": [
            {"id": str(expense.pk), "kind": expense.kind,
             "amount_paise": expense.amount_paise, "spent_on": expense.spent_on}
            for expense in expenses
        ],
        "breakdowns": [
            {"id": str(breakdown.pk), "reported_at": breakdown.reported_at,
             "note": breakdown.note, "returned_at": breakdown.returned_at,
             "recovery_plan_id": getattr(getattr(breakdown, "recovery_plan", None), "pk", None)}
            for breakdown in breakdowns
        ],
        "cost_this_month_paise": sum(
            expense.amount_paise for expense in expenses
            if expense.spent_on.year == today.year and expense.spent_on.month == today.month
        ),
        "breakdown_count": len(breakdowns),
        "fines": [fine_detail(fine) for fine in fines],
    }


def _cannot_take(vehicle, dates, out_of_service):
    """Upcoming lessons that the vehicle can't take as things are, soonest first, and why."""
    now = clock.now()
    papers = {kind: due_on for kind, due_on in dates.items() if kind != VehicleDueDate.Kind.SERVICE}
    upcoming = (
        Lesson.objects.filter(vehicle=vehicle, status__in=ACTIVE, ends_at__gt=now)
        .without_expired_drafts(now)
        .select_related("person", "instructor")
        .order_by("starts_at", "pk")
    )
    rows = []
    for lesson in upcoming:
        day = timezone.localtime(lesson.starts_at).date()
        reasons = ["out_of_service"] if out_of_service else []
        reasons += [kind for kind, due_on in papers.items() if due_on is None or due_on < day]
        if reasons:
            rows.append({**lesson_ref(lesson), "reasons": reasons})
    return rows


def list_vehicles():
    return [detail(vehicle) for vehicle in Vehicle.objects.order_by("type", "name", "pk")]


def record_expense(vehicle_id, values):
    vehicle = get_object_or_404(Vehicle, pk=vehicle_id)
    expense = VehicleExpense.objects.create(vehicle=vehicle, **values)
    return {
        "id": str(expense.pk), "kind": expense.kind,
        "amount_paise": expense.amount_paise, "spent_on": expense.spent_on,
    }


@transaction.atomic
def renew(vehicle_id, dates):
    vehicle = get_object_or_404(Vehicle.objects.select_for_update(), pk=vehicle_id)
    # Retain earlier records: the latest date of each kind governs vehicle fitness.
    current = latest_dates(vehicle)
    for kind, due_on in dates.items():
        if current[kind] != due_on:
            VehicleDueDate.objects.create(vehicle=vehicle, kind=kind, due_on=due_on)
    return detail(vehicle)


def affected_lessons(vehicle, due_on):
    today = timezone.localtime(clock.now()).date()
    return (
        Lesson.objects.filter(
            vehicle=vehicle,
            status__in=ACTIVE,
            starts_at__date__gt=due_on,
            starts_at__date__gte=today,
        )
        .select_related("person", "instructor")
        .order_by("starts_at", "pk")
    )


def _lock(vehicle_id):
    """Holds the vehicle until the transaction ends, so that two reports at once become one."""
    return get_object_or_404(Vehicle.objects.select_for_update(), pk=vehicle_id)


def hold_all_in_service():
    """Until the transaction ends, no vehicle can break down or return."""
    list(Vehicle.objects.order_by("pk").select_for_update(no_key=True).values_list("pk"))


@transaction.atomic
def take_out_of_service(vehicle_id, user):
    """The vehicle's current breakdown, recorded now unless it already has one."""
    vehicle = _lock(vehicle_id)
    current = vehicle.breakdowns.filter(returned_at=None).order_by("reported_at", "pk").first()
    return current or vehicle.breakdowns.create(reported_by=user, reported_at=clock.now())


@transaction.atomic
def return_to_service(vehicle_id):
    vehicle = _lock(vehicle_id)
    vehicle.breakdowns.filter(returned_at=None).update(returned_at=clock.now())
    return vehicle
