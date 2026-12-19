"""Recovery Plans: proposed fixes for the lessons that a disruption affects.

Building one moves nothing and tells nobody. Only Office's approval does.
"""

from datetime import datetime, time, timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from automation.models import RecoveryItem, RecoveryPlan
from common import clock
from common.errors import invalid, not_found
from config.school import RECOVERY_DAYS
from fleet import services as fleet
from instructors import services as instructors
from scheduling import engine, lessons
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


def approve(plan_id, user):
    lessons.release_expired_drafts(clock.now())
    return _approve(plan_id, user)


@transaction.atomic
def _approve(plan_id, user):
    """Move every lesson whose fix still holds, all at once. The others stay open for Office."""
    fleet.hold_all_in_service()  # Before the plan, as `return_vehicle` does
    instructors.hold_all_availability()
    plan, items = _lock_plan(plan_id)
    items = [item for item in items if item.is_open]
    decided = [item for item in items if item.chosen is not None]
    result = {
        "applied": [],
        "stale": [],
        "undecided": [item.pk for item in items if item.chosen is None],
    }
    if not decided:
        return result

    lessons.lock_days(
        timezone.localtime(start).date()
        for item in decided
        for start in (item.lesson.starts_at, _chosen_start(item))
    )
    holding = engine.fixes_that_hold([_fix(item) for item in decided], _load_school())
    for item in decided:
        option = holding.fixes.get(item.lesson_id)
        if option is None:
            result["stale"].append(item.pk)
            continue
        lessons.move_by_school(item.lesson, option, user, reason=title(plan))
        item.applied_at = clock.now()
        item.save(update_fields=["applied_at"])
        result["applied"].append(item.pk)
    # Nothing is chosen for Office here, or a second tap could approve a fix they never saw.
    _find_options([item for item in items if item.applied_at is None], plan, _load_school())
    return result


@transaction.atomic
def choose(plan_id, item_id, chosen):
    """Give one lesson another of its options, then check the rest again around it.

    Fixes it leaves possible stay as they are. A lesson whose fix it takes gets a new one, for
    Office to see before approving.
    """
    plan, items = _lock_plan(plan_id)
    picked = next((item for item in items if item.pk == item_id), None)
    if picked is None:
        raise not_found()
    if not picked.is_open:
        raise invalid("This lesson has already moved, taken place or been cancelled.")
    if chosen >= len(picked.options):
        raise invalid("Choose one of the options.", field="chosen")
    picked.chosen, picked.decision_reason = chosen, ""
    picked.save(update_fields=["chosen", "decision_reason"])

    others = [item for item in items if item.is_open and item != picked]
    decided = [picked, *(item for item in others if item.chosen is not None)]
    holding = engine.fixes_that_hold([_fix(item) for item in decided], _load_school())
    displaced = {item.pk for item in decided if item.lesson_id not in holding.fixes}
    _find_options(
        [item for item in [picked, *others] if item.chosen is None or item.pk in displaced],
        plan,
        holding.school,
        choose_for=displaced - {picked.pk},
    )


def _lock_plan(plan_id):
    """An open plan and its items, held with their lessons until the transaction ends."""
    plan = get_object_or_404(RecoveryPlan.objects.select_for_update(), pk=plan_id)
    if plan.closed_at:
        raise invalid("This plan is closed.")
    items = (
        plan.items.select_related("lesson__person", "lesson__vehicle")
        .select_for_update(of=("self", "lesson"))
        .order_by("lesson_id")
    )
    return plan, sorted(items, key=lambda item: item.pk)


def _search_days():
    today = timezone.localtime(clock.now()).date()
    return today, today + RECOVERY_DAYS


def _load_school():
    return load_school(*_search_days())


def _disrupted(lesson, undecided=False):
    return engine.Disrupted(
        request=build_request(lesson.person_id, *_search_days(), replacing=lesson.pk),
        instructor_id=lesson.instructor_id,
        starts_at=lesson.starts_at,
        is_test=lesson.kind == LessonKind.TEST,
        undecided=undecided,
    )


def _chosen_start(item):
    return datetime.fromisoformat(item.options[item.chosen]["starts_at"])


def _fix(item):
    """The item's chosen option, as the engine sees it."""
    option = item.options[item.chosen]
    return engine.Slot(
        request=build_request(item.lesson.person_id, *_search_days(), replacing=item.lesson_id),
        instructor_id=int(option["instructor"]["id"]),
        vehicle_id=int(option["vehicle"]["id"]),
        starts_at=_chosen_start(item),
    )


def _find_options(items, plan, school, choose_for=frozenset()):
    """Look again for what could fix these lessons. Office decides, except for `choose_for`."""
    by_lesson = {item.lesson_id: item for item in items}
    disrupted = [_disrupted(item.lesson, undecided=item.pk not in choose_for) for item in items]
    for repair in engine.repair_breakdown(disrupted, school):
        item = by_lesson[repair.disrupted.request.replacing]
        for field, value in _proposal(repair, item.lesson, plan.breakdown.vehicle).items():
            setattr(item, field, value)
        item.save(update_fields=["options", "chosen", "decision_reason"])


def _proposal(repair, lesson, vehicle):
    """What a Recovery Plan's item says about the engine's answer for its lesson."""
    return {
        "options": OptionSerializer(repair.options, many=True).data,
        "chosen": repair.chosen,
        "decision_reason": _decision_reason(repair, lesson, vehicle),
    }


def _plan_for_breakdown(breakdown):
    vehicle = breakdown.vehicle
    now = timezone.localtime(clock.now())
    midnight = datetime.combine(now.date() + timedelta(days=1), time.min, now.tzinfo)
    affected = {
        lesson.pk: lesson
        for lesson in vehicle.lessons.without_expired_drafts(now).filter(
            status__in=UPCOMING,
            ends_at__gt=now,
            starts_at__lt=midnight,
        ).select_related("person").order_by("pk").select_for_update(of=("self",))
    }
    repairs = engine.repair_breakdown(
        [_disrupted(lesson) for lesson in affected.values()], _load_school()
    )
    plan = RecoveryPlan.objects.create(cause=RecoveryPlan.Cause.BREAKDOWN, breakdown=breakdown)
    # Placed by Priority, but listed in the order of the Day.
    for repair in sorted(repairs, key=lambda repair: repair.disrupted.starts_at):
        lesson = affected[repair.disrupted.request.replacing]
        RecoveryItem.objects.create(
            plan=plan, lesson=lesson, **_proposal(repair, lesson, vehicle)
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
    if repair.options:
        return "The options have changed, so this needs your decision."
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
    still_open = [item for item in items if item.is_open]
    moved = sum(item.applied_at is not None for item in items)
    undecided = sum(item.chosen is None for item in still_open)
    fixed = len(still_open) - undecided
    parts = [f"{moved} moved"] if moved else []
    if fixed:
        parts.append(f"{fixed} {'has' if fixed == 1 else 'have'} a proposed fix")
    if undecided:
        parts.append(f"{undecided} {'needs' if undecided == 1 else 'need'} your decision")
    affected = "1 lesson affected." if len(items) == 1 else f"{len(items)} lessons affected."
    if not parts:
        return affected
    *most, last = parts
    return f"{affected} {', '.join(most)}{' and ' if most else ''}{last}."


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
                "is_open": item.is_open,
            }
            for item in items
        ],
    }


def _waiting(plan, items):
    """The first learner whose lesson should have started, for Office to call."""
    if plan.closed_at:
        return None
    for item in items:
        if item.is_open and item.lesson.starts_at <= clock.now():
            person = item.lesson.person
            return {"learner": ref(person), "phone": person.phone}
    return None
