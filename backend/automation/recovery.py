"""Recovery Plans: proposed fixes for the lessons that a disruption affects.

Building one moves nothing and tells nobody. Only Office's approval does.
"""

import hashlib
import json
from collections import defaultdict
from dataclasses import replace
from datetime import datetime, time, timedelta

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone

from automation.models import ContactOutcome, RecoveryItem, RecoveryPlan
from common import clock
from common.errors import ApiError, invalid, not_found
from config.school import RECOVERY_DAYS
from fleet import services as fleet
from instructors import services as instructors
from notifications.models import Message
from notifications.services import lesson_place, send_message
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


@transaction.atomic
def record_leave(instructor_id, data):
    """Record leave, and plan for the lessons it affects today. Returns the instructor, with the
    plan's id if there is one.
    """
    fleet.hold_all_in_service()  # Before the instructor, as `approve` does
    return _leave_recorded(instructors.add_leave(instructor_id, data))


@transaction.atomic
def correct_leave(instructor_id, leave_id, data):
    """As `record_leave`, keeping the plan's fixes for the lessons that are still affected."""
    fleet.hold_all_in_service()
    return _leave_recorded(instructors.update_leave(instructor_id, leave_id, data))


def _leave_recorded(leave):
    plan = _plan_for_absence(leave)
    instructor = leave.instructor
    return {
        **instructors.detail(instructor, affected_lessons=instructors.affected(instructor)),
        "recovery_plan_id": plan and plan.pk,
    }


def prepare_today(instructor_id, leave_id):
    """Plan today's lessons for leave that is already recorded. Returns the plan, or None.

    It changes neither the leave nor any lesson, and asking again gives the same plan.
    """
    with transaction.atomic():
        fleet.hold_all_in_service()  # Before the instructor, as `approve` does
        return _plan_for_absence(instructors.hold_leave(instructor_id, leave_id))


def review_revision(items):
    """A name for what Office is looking at: every lesson still to fix, and what is proposed for it.

    Reading the plan or calling somebody doesn't change it.
    """
    review = [
        [
            item.pk,
            [
                item.lesson.instructor_id,
                item.lesson.vehicle_id,
                item.lesson.starts_at.isoformat(),
                item.lesson.ends_at.isoformat(),
            ],
            item.options,
            item.chosen,
        ]
        for item in sorted(items, key=lambda item: item.pk)
        if item.is_open
    ]
    return hashlib.sha256(json.dumps(review, sort_keys=True).encode()).hexdigest()[:32]


class ReviewChanged(Exception):
    pass


def _check_reviewed(items, expected):
    if review_revision(items) != expected:
        raise ReviewChanged()


def review_changed(plan_id):
    """The refusal of a choice or an approval made on an older review, with the current one."""
    from automation.serializers import RecoveryPlanSerializer

    return ApiError(
        409,
        "REVIEW_CHANGED",
        "This plan changed after you opened it. Nothing was applied. Review the updated plan.",
        options=[RecoveryPlanSerializer(plan_details(plan_id)).data],
    )


def approve(plan_id, user, expected):
    lessons.release_expired_drafts(clock.now())
    try:
        return _approve(plan_id, user, expected)
    except ReviewChanged:
        raise review_changed(plan_id) from None


@transaction.atomic
def _approve(plan_id, user, expected):
    """Move every lesson whose fix still holds, all at once. The others stay open for Office."""
    fleet.hold_all_in_service()  # Before the plan, as `return_vehicle` does
    instructors.hold_all_availability()
    plan, items = _lock_plan(plan_id)
    _check_reviewed(items, expected)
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
    changes = defaultdict(list)
    for item in decided:
        option = holding.fixes.get(item.lesson_id)
        if option is None:
            result["stale"].append(item.pk)
            continue
        before = lesson_place(item.lesson.starts_at, item.lesson.instructor.name, item.lesson.vehicle.name)
        after = lesson_place(option.starts_at, option.instructor.name, option.vehicle.name)
        changes[item.lesson.person].append((item.lesson, f"Before: {before}.\nNow: {after}."))
        lessons.move_by_school(item.lesson, option, user, reason=title(plan))
        item.applied_at = clock.now()
        # Its new place meets every Need, so no other plan has to fix it either.
        RecoveryItem.objects.filter(
            lesson=item.lesson, applied_at=None, plan__closed_at=None
        ).update(applied_at=item.applied_at)
        result["applied"].append(item.pk)
    # Nothing is chosen for Office here, or a second tap could approve a fix they never saw.
    _find_options([item for item in items if item.applied_at is None], plan, _load_school())
    for person, moves in changes.items():
        intro = "FirstGear moved your lesson." if len(moves) == 1 else "FirstGear moved these lessons."
        send_message(
            person=person, kind="lesson-change", subject="FirstGear: lesson change",
            body="\n\n".join([intro, *(text for _, text in moves)]),
            lesson=moves[0][0], recovery_plan=plan,
        )
    return result


def choose(plan_id, item_id, chosen, expected):
    try:
        _choose(plan_id, item_id, chosen, expected)
    except ReviewChanged:
        raise review_changed(plan_id) from None


@transaction.atomic
def _choose(plan_id, item_id, chosen, expected):
    """Give one lesson another of its options, then check the rest again around it.

    Fixes it leaves possible stay as they are. A lesson whose fix it takes gets a new one, for
    Office to see before approving.
    """
    fleet.hold_all_in_service()  # As `approve` does, because it may mark this plan's items too
    plan, items = _lock_plan(plan_id)
    picked = next((item for item in items if item.pk == item_id), None)
    if picked is None:
        raise not_found()
    if not picked.is_open:
        raise invalid("This lesson has already moved, taken place or been cancelled.")
    _check_reviewed(items, expected)
    if chosen >= len(picked.options):
        raise invalid("Choose one of the options.", field="chosen")
    picked.chosen, picked.decision_reason = chosen, ""
    picked.save(update_fields=["chosen", "decision_reason"])

    others = [item for item in items if item.is_open and item != picked]
    _recheck([picked, *others], plan, leave_to_office={picked.pk})


def _recheck(items, plan, leave_to_office=frozenset(), choose_for=frozenset()):
    """Keep the fixes that still hold, earlier items first, and look again for all the others.

    A lesson that loses its fix gets a new one, as do those in `choose_for`.
    """
    decided = [item for item in items if item.chosen is not None]
    holding = engine.fixes_that_hold([_fix(item) for item in decided], _load_school())
    displaced = {item.pk for item in decided if item.lesson_id not in holding.fixes}
    _find_options(
        [item for item in items if item.chosen is None or item.pk in displaced],
        plan,
        holding.school,
        choose_for=(displaced | choose_for) - leave_to_office,
    )


def _lock_plan(plan_id):
    """An open plan and its items, held with their lessons until the transaction ends."""
    plan = get_object_or_404(RecoveryPlan.objects.select_for_update(), pk=plan_id)
    if plan.closed_at:
        raise invalid("This plan is closed.")
    return plan, _lock_items(plan)


def _lock_items(plan):
    items = (
        plan.items.select_related("lesson__person", "lesson__vehicle", "lesson__instructor", "lesson__draft")
        .select_for_update(of=("self", "lesson"))
        .order_by("lesson_id")
    )
    return sorted(items, key=lambda item: item.pk)


def _search_days():
    today = timezone.localtime(clock.now()).date()
    return today, today + RECOVERY_DAYS


def _load_school():
    return load_school(*_search_days())


def _replacement(lesson):
    request = build_request(lesson.person_id, *_search_days(), replacing=lesson.pk)
    if lesson.kind == LessonKind.TEST:
        return replace(request, fixed_start=lesson.starts_at)
    return request


def _disrupted(lesson, undecided=False):
    return engine.Disrupted(
        request=_replacement(lesson),
        instructor_id=lesson.instructor_id,
        vehicle_id=lesson.vehicle_id,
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
        request=_replacement(item.lesson),
        instructor_id=int(option["instructor"]["id"]),
        vehicle_id=int(option["vehicle"]["id"]),
        starts_at=_chosen_start(item),
    )


def _find_options(items, plan, school, choose_for=frozenset()):
    """Look again for what could fix these lessons. Office decides, except for `choose_for`."""
    by_lesson = {item.lesson_id: item for item in items}
    disrupted = [_disrupted(item.lesson, undecided=item.pk not in choose_for) for item in items]
    for repair in engine.repair_lessons(disrupted, school):
        item = by_lesson[repair.disrupted.request.replacing]
        item.options = OptionSerializer(repair.options, many=True).data
        item.chosen = repair.chosen
        item.decision_reason = _decision_reason(repair, item.lesson, plan)
        item.save(update_fields=["options", "chosen", "decision_reason"])


def _rest_of_today(schedule):
    """Those of these lessons that could still take place today, in the order of the Day."""
    now = timezone.localtime(clock.now())
    midnight = datetime.combine(now.date() + timedelta(days=1), time.min, now.tzinfo)
    affected = (
        schedule.without_expired_drafts(now)
        .filter(status__in=UPCOMING, ends_at__gt=now, starts_at__lt=midnight)
        .select_related("person", "vehicle", "draft")
        .order_by("pk")
        .select_for_update(of=("self",))
    )
    return sorted(affected, key=lambda lesson: (lesson.starts_at, lesson.pk))


def _add_items(plan, affected):
    """Items with nothing proposed yet."""
    return [
        RecoveryItem.objects.create(plan=plan, lesson=lesson, options=[]) for lesson in affected
    ]


def _plan_for_breakdown(breakdown):
    plan = RecoveryPlan.objects.create(cause=RecoveryPlan.Cause.BREAKDOWN, breakdown=breakdown)
    items = _add_items(plan, _rest_of_today(breakdown.vehicle.lessons))
    _find_options(items, plan, _load_school(), choose_for={item.pk for item in items})
    return plan


def _plan_for_absence(leave):
    """The plan for the lessons that the leave affects today, or None if none needs a fix."""
    affected = _rest_of_today(instructors.lessons_during(leave))
    plan = RecoveryPlan.objects.select_for_update().filter(leave=leave).first()
    if plan is None:
        if not affected:
            return None
        plan = RecoveryPlan.objects.create(cause=RecoveryPlan.Cause.ABSENCE, leave=leave)

    kept = _drop_outdated(plan, affected)
    planned = {item.lesson_id for item in kept}
    new = _add_items(plan, [lesson for lesson in affected if lesson.pk not in planned])
    # A lesson missed on an earlier day of the leave stays as it was, for Office to deal with.
    to_fix = [item for item in kept if item.lesson.ends_at > clock.now()] + new
    without_options = {item.pk for item in to_fix if not item.options}
    _recheck(to_fix, plan, choose_for=without_options)

    plan.closed_at = None if kept or new else clock.now()
    plan.save(update_fields=["closed_at"])
    return plan if affected else None


def _drop_outdated(plan, affected):
    """Remove what no longer fits the leave, which may have been corrected since the plan was made.
    Returns the items still to fix.
    """
    during = set(instructors.lessons_during(plan.leave).values_list("pk", flat=True))
    affected_ids = {lesson.pk for lesson in affected}
    kept = []
    for item in _lock_items(plan):
        can_go_ahead = item.is_unresolved and item.lesson_id not in during
        moved_into_leave = not item.is_open and item.lesson_id in affected_ids
        if can_go_ahead or moved_into_leave:
            item.delete()
        elif item.is_open:
            kept.append(item)
    return kept


def _decision_reason(repair, lesson, plan):
    """Why Office has to decide, or nothing if a fix was chosen."""
    if repair.chosen is not None:
        return ""
    vehicle = lesson.vehicle
    if repair.disrupted.is_test:
        reserved = f"{vehicle.name} is reserved for {lesson.person.name}'s driving test"
        if repair.options:
            changing = "instructor" if plan.leave else "car"
            return f"{reserved}. Changing a test-day {changing} needs your decision."
        return f"{reserved}, and no other {vehicle.type} and instructor can make that time."
    if repair.options:
        return "The options have changed, so this needs your decision."
    other = "instructor" if plan.leave else f"{vehicle.type}, instructor"
    return (
        f"No other {other} or time in the next {RECOVERY_DAYS.days} days meets every Need."
    )


def title(plan):
    if plan.leave:
        return f"{plan.leave.instructor.name} is on leave"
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
        RecoveryPlan.objects.select_related("breakdown__vehicle", "leave__instructor"), pk=plan_id
    )
    items = list(
        plan.items.select_related("lesson__person", "lesson__instructor", "lesson__vehicle")
        .order_by("lesson__starts_at", "pk")
    )
    contacts = plan_contacts(plan)
    return {
        "id": plan.pk,
        "cause": {
            "kind": plan.cause,
            "title": title(plan),
            "vehicle": ref(plan.breakdown.vehicle) if plan.breakdown else None,
            "instructor": ref(plan.leave.instructor) if plan.leave else None,
            "leave_id": plan.leave_id,
            "starts_at": plan.leave.starts_at if plan.leave else plan.breakdown.reported_at,
            "ends_at": plan.leave.ends_at if plan.leave else plan.breakdown.returned_at,
        },
        "now": clock.now(),
        "review_revision": review_revision(items),
        "closed_at": plan.closed_at,
        "waiting": _waiting(plan, items),
        "unreached": [
            {"learner": row["learner"], "phone": row["phone"]}
            for row in contacts if row["needs_call"]
        ],
        "contacts": contacts,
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


def _latest_messages(plan):
    """The newest message to each learner about this plan. Any older one no longer counts."""
    latest = {}
    for message in plan.messages.select_related("person").order_by("-pk"):
        latest.setdefault(message.person_id, message)
    return list(latest.values())


def _latest_call(calls):
    return calls.order_by("-pk").first()


def _call_details(call):
    return call and {"outcome": call.outcome, "at": call.created_at, "by": call.contacted_by.email}


def plan_contacts(plan):
    """What became of telling each learner, those Office still has to call first.

    A message that was sent may not have been read, and a call that nobody answered is still owed.
    """
    rows = []
    for message in _latest_messages(plan):
        call = _latest_call(message.contacts.select_related("contacted_by"))
        failed = message.email_status in (Message.EmailStatus.FAILED, Message.EmailStatus.SKIPPED)
        reached = call is not None and call.outcome == ContactOutcome.Outcome.REACHED
        rows.append({
            "message_id": message.pk,
            "learner": ref(message.person),
            "phone": message.person.phone,
            "email_status": message.email_status,
            "posted_at": message.created_at,
            "call": _call_details(call),
            "needs_call": failed and not reached,
        })
    return sorted(rows, key=lambda row: (not row["needs_call"], row["message_id"]))


def _waiting_item(plan, items):
    """The first lesson that should be under way, for Office to call its learner."""
    if plan.closed_at:
        return None
    now = clock.now()
    return next(
        (item for item in items if item.is_open and item.lesson.starts_at <= now < item.lesson.ends_at),
        None,
    )


def _waiting(plan, items):
    item = _waiting_item(plan, items)
    if item is None:
        return None
    person = item.lesson.person
    return {
        "item_id": item.pk,
        "learner": ref(person),
        "phone": person.phone,
        "starts_at": item.lesson.starts_at,
        "call": _call_details(_latest_call(item.contacts.select_related("contacted_by"))),
    }


def is_anyone_waiting(plan):
    return _waiting_item(plan, plan.items.all()) is not None


@transaction.atomic
def record_contact(plan_id, user, outcome, message_id=None, waiting_item_id=None):
    """Record what came of a call that Office made. It never records one by itself."""
    plan = get_object_or_404(RecoveryPlan.objects.select_for_update(), pk=plan_id)
    if message_id is not None:
        if not plan.messages.filter(pk=message_id).exists():
            raise not_found()
        if message_id not in [message.pk for message in _latest_messages(plan)]:
            raise ApiError(
                409, "CONTACT_CHANGED",
                "There is a newer message for this learner. Check it, then call again.",
            )
    else:
        item = _waiting_item(plan, plan.items.select_related("lesson__draft").order_by("lesson__starts_at", "pk"))
        if not plan.items.filter(pk=waiting_item_id).exists():
            raise not_found()
        if item is None or item.pk != waiting_item_id:
            raise ApiError(409, "CONTACT_CHANGED", "This learner is no longer waiting for the lesson.")
    ContactOutcome.objects.create(
        plan=plan, message_id=message_id, waiting_item_id=waiting_item_id, outcome=outcome,
        contacted_by=user,
    )


def _own_reports(user):
    return RecoveryPlan.objects.filter(
        cause=RecoveryPlan.Cause.BREAKDOWN, breakdown__reported_by=user
    ).select_related("breakdown__vehicle").prefetch_related("items__lesson__draft")


def reported_incidents(user):
    """The breakdowns this instructor reported that are open, or that they reported today."""
    now = timezone.localtime(clock.now())
    midnight = datetime.combine(now.date(), time.min, now.tzinfo)
    reports = _own_reports(user).filter(
        Q(closed_at=None) | Q(breakdown__reported_at__gte=midnight)
    )
    return [_incident(plan) for plan in reports.order_by("-breakdown__reported_at", "-pk")]


def reported_incident(user, plan_id):
    return _incident(get_object_or_404(_own_reports(user), pk=plan_id))


def _incident(plan):
    """What the instructor who reported a breakdown may know: no learner, and no choice of Office's."""
    items = plan.items.all()
    remaining = 0 if plan.closed_at else sum(item.is_open for item in items)
    if not items:
        state = "no_lessons"
    elif not remaining:
        state = "decided"
    elif any(item.applied_at for item in items):
        state = "partly_decided"
    else:
        state = "awaiting_office"
    return {
        "id": plan.pk,
        "vehicle": ref(plan.breakdown.vehicle),
        "reported_at": plan.breakdown.reported_at,
        "state": state,
        "affected": len(items),
        "remaining": remaining,
        "returned_at": plan.breakdown.returned_at,
    }
