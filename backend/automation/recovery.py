"""Recovery Plans: proposed fixes for the lessons that a disruption affects.

Building one moves nothing and tells nobody. Only Office's approval does.
"""

from datetime import datetime, time, timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from automation.models import RecoveryItem, RecoveryPlan
from common import clock
from config.school import RECOVERY_DAYS
from fleet import services as fleet
from scheduling import engine
from scheduling.models import UPCOMING, LessonKind
from scheduling.serializers import OptionSerializer
from scheduling.services import build_request, lesson_details, load_school, ref


@transaction.atomic
def report_breakdown(vehicle_id, user):
    """Take the vehicle out of service and plan for its lessons. Returns the plan, and whether it
    is new: reporting the same breakdown again gives the same plan.
    """
    breakdown = fleet.take_out_of_service(vehicle_id, user)
    plan = RecoveryPlan.objects.filter(breakdown=breakdown).first()
    if plan:
        return plan, False
    return _plan_for_breakdown(breakdown), True


@transaction.atomic
def return_vehicle(vehicle_id):
    """Back in service. Lessons not yet moved can go ahead in it, so any open plan is closed."""
    vehicle = fleet.return_to_service(vehicle_id)
    RecoveryPlan.objects.filter(breakdown__vehicle=vehicle, closed_at=None).update(
        closed_at=clock.now()
    )
    return vehicle


def _plan_for_breakdown(breakdown):
    vehicle = breakdown.vehicle
    now = timezone.localtime(clock.now())
    today, last_day = now.date(), now.date() + RECOVERY_DAYS
    midnight = datetime.combine(today + timedelta(days=1), time.min, now.tzinfo)
    lessons = {
        lesson.pk: lesson
        for lesson in vehicle.lessons.filter(
            status__in=UPCOMING,
            ends_at__gt=now,
            starts_at__lt=midnight,
        ).select_related("person")
    }
    repairs = engine.repair_breakdown(
        [
            engine.Disrupted(
                request=build_request(lesson.person_id, today, last_day, replacing=lesson.pk),
                instructor_id=lesson.instructor_id,
                starts_at=lesson.starts_at,
                is_test=lesson.kind == LessonKind.TEST,
            )
            for lesson in lessons.values()
        ],
        load_school(today, last_day),
    )
    plan = RecoveryPlan.objects.create(cause=RecoveryPlan.Cause.BREAKDOWN, breakdown=breakdown)
    # Placed by Priority, but listed in the order of the Day.
    for repair in sorted(repairs, key=lambda repair: repair.disrupted.starts_at):
        lesson = lessons[repair.disrupted.request.replacing]
        RecoveryItem.objects.create(
            plan=plan,
            lesson=lesson,
            options=OptionSerializer(repair.options, many=True).data,
            chosen=repair.chosen,
            decision_reason=_decision_reason(repair, lesson, vehicle),
        )
    return plan


def _decision_reason(repair, lesson, vehicle):
    """Why Office has to decide, or nothing if a fix was chosen."""
    if repair.chosen is not None:
        return ""
    if repair.disrupted.is_test:
        reserved = f"{vehicle.name} is reserved for {lesson.person.name}'s driving test"
        if repair.options:
            return f"{reserved}. Changing a test-day car needs your decision."
        return f"{reserved}, and no other {vehicle.type} and instructor can make that time."
    return (
        f"No other {vehicle.type}, instructor or time in the next {RECOVERY_DAYS.days} days "
        "meets every Need."
    )


def title(plan):
    return f"{plan.breakdown.vehicle.name} won't start"


def summary(plan):
    """How much of the plan is ready, in a sentence or two."""
    items = plan.items.all()
    if not items:
        return "No lessons affected today."
    undecided = sum(item.chosen is None for item in items)
    fixed = len(items) - undecided
    parts = [f"{fixed} {'has' if fixed == 1 else 'have'} a proposed fix"] if fixed else []
    if undecided:
        parts.append(f"{undecided} {'needs' if undecided == 1 else 'need'} your decision")
    affected = "1 lesson" if len(items) == 1 else f"{len(items)} lessons"
    return f"{affected} affected. {' and '.join(parts)}."


def plan_details(plan_id):
    plan = get_object_or_404(
        RecoveryPlan.objects.select_related("breakdown__vehicle"), pk=plan_id
    )
    items = list(
        plan.items.select_related("lesson__person", "lesson__instructor", "lesson__vehicle")
        .order_by("pk")
    )
    return {
        "id": plan.pk,
        "cause": {
            "kind": plan.cause,
            "title": title(plan),
            "vehicle": ref(plan.breakdown.vehicle),
        },
        "closed_at": plan.closed_at,
        "waiting": _waiting(plan, items),
        "items": [
            {
                "id": item.pk,
                "lesson": lesson_details(item.lesson),
                "options": item.options,
                "chosen": item.chosen,
                "decision_reason": item.decision_reason or None,
                "told": item.applied_at is not None,
            }
            for item in items
        ],
    }


def _waiting(plan, items):
    """The first learner whose lesson should have started, for Office to call."""
    if plan.closed_at:
        return None
    for item in items:
        if item.applied_at is None and item.lesson.starts_at <= clock.now():
            person = item.lesson.person
            return {"learner": ref(person), "phone": person.phone}
    return None
