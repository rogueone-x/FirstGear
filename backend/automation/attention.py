"""Attention rules are independent producers; registering a rule doesn't change another."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Exists, OuterRef, Subquery
from django.utils import timezone

from automation import recovery
from automation.models import RecoveryItem, RecoveryPlan
from common import clock
from config.school import VEHICLE_NOTICE_DAYS
from courses.models import Enrolment
from crm.models import RepeatEnquiry
from crm.services import CALL_WITHIN, first_call_due
from finance import services as finance
from fleet.models import Breakdown, Vehicle, VehicleDueDate
from fleet.services import affected_lessons, latest_dates
from instructors.models import Leave
from instructors.services import lessons_during
from learners.models import Person
from licensing.models import Licence, RTOTest
from notifications.models import Message
from scheduling import unplaced

IST = ZoneInfo("Asia/Kolkata")
EXPIRY_NOTICE_DAYS = 30
TEST_WAIT_DAYS = 30


@dataclass(frozen=True)
class AttentionItem:
    key: str
    kind: str
    urgency: str
    title: str
    detail: str
    due_at: datetime | None
    action: dict[str, str]
    context: dict | None = None


def about(subject, subject_id, task, **details):
    """The item's `context`: what it is about and the task that resolves it."""
    return {
        "subject": subject, "subject_id": subject_id, "task": task, "date": None, "leave_id": None,
        "paper": None, "learner_id": None, "test_id": None, "waiting": False, "contacts_needed": 0,
        **details,
    }


Rule = Callable[[], list[AttentionItem]]
_rules: list[Rule] = []


def attention_rule(rule: Rule) -> Rule:
    _rules.append(rule)
    return rule


def current_licences(today):
    latest = (
        Licence.objects.filter(
            person_id=OuterRef("person_id"), kind="learners", issued_on__lte=today
        )
        .order_by("-issued_on", "-pk")
        .values("pk")[:1]
    )
    full_licence = Licence.objects.filter(
        person_id=OuterRef("person_id"), kind="full", issued_on__lte=today
    )
    passed_test = RTOTest.objects.filter(
        person_id=OuterRef("person_id"), kind="driving", result="passed"
    )
    pending_test = RTOTest.objects.filter(
        person_id=OuterRef("person_id"), kind="driving", result="pending"
    )
    return (
        Licence.objects.filter(
            kind="learners",
            issued_on__lte=today,
            person__enrolments__isnull=False,
            pk=Subquery(latest),
        )
        .annotate(
            has_full=Exists(full_licence),
            has_passed=Exists(passed_test),
            has_pending=Exists(pending_test),
        )
        .filter(has_full=False, has_passed=False)
        .select_related("person")
        .distinct()
    )


def local_today():
    return timezone.localtime(clock.now(), IST).date()


def item(licence, *, kind, today, title, detail, action, task, target="/office/learners"):
    return AttentionItem(
        key=f"{kind}:{licence.person_id}",
        kind=kind,
        urgency="now" if licence.expires_on <= today else "soon",
        title=title,
        detail=detail,
        due_at=datetime.combine(licence.expires_on, time.max, IST),
        action={"label": action, "target": target},
        context=about(
            "learner", licence.person_id, task, date=licence.expires_on,
            learner_id=licence.person_id,
        ),
    )


@attention_rule
def licence_expiry():
    today = local_today()
    licences = current_licences(today).filter(
        expires_on__lte=today + timedelta(days=EXPIRY_NOTICE_DAYS)
    )
    return [
        item(
            licence,
            kind="licence-expiry",
            today=today,
            title=(
                f"{licence.person.name}'s learner's licence has expired"
                if licence.expires_on < today
                else f"{licence.person.name}'s learner's licence is running out"
            ),
            detail=f"Expires on {licence.expires_on.isoformat()}.",
            action="Review learner",
            task="renewal",
        )
        for licence in licences
    ]


@attention_rule
def driving_test_open():
    today = local_today()
    licences = current_licences(today).filter(
        issued_on__lte=today - timedelta(days=TEST_WAIT_DAYS),
        has_pending=False,
    ).annotate(failed=Exists(RTOTest.objects.filter(
        person_id=OuterRef("person_id"), kind="driving", result="failed",
    )))
    return [
        _booking_item(licence, today)
        for licence in licences
    ]


def _booking_item(licence, today):
    name = licence.person.name
    target, task = "/office/learners", "eligibility"
    if licence.expires_on < today:
        title = f"{name} needs a valid learner's licence for a driving test"
        detail = f"The learner's licence expired on {licence.expires_on.isoformat()}."
        action, task = "Review learner", "renewal"
    elif licence.failed:
        title = f"{name} needs a new driving test date"
        detail = "The last attempt was unsuccessful. Arrange more practice and a new date."
        action, task = "Book a new date", "appointment"
        target = f"/office/learners/{licence.person_id}#book-test"
    else:
        title = f"{name} can book a driving test"
        detail = f"The test opened on {(licence.issued_on + timedelta(days=TEST_WAIT_DAYS)).isoformat()}."
        action = "Book driving test"
    return item(licence, kind="driving-test-open", today=today, title=title,
                detail=detail, action=action, target=target, task=task)


@attention_rule
def unpaid_balances():
    today = local_today()
    tests = {}
    for test in finance.pending_payment_tests(today):
        tests.setdefault(test.person_id, test)
    items = []
    for person in finance.bill_people(Person.objects.filter(pk__in=tests)):
        test = tests[person.pk]
        balance = finance.bill(person)["balance_paise"]
        if balance > 0:
            items.append(AttentionItem(
                key=f"unpaid-balance:{person.pk}", kind="unpaid-balance",
                urgency="now" if test.test_on == today else "soon",
                title=f"{person.name} has {finance.rupees(balance)} unpaid",
                detail=f"Driving test on {test.test_on:%d %B %Y}.",
                due_at=datetime.combine(test.test_on, time.max, IST),
                action={"label": "Open bill and send reminder", "target": f"/office/learners/{person.pk}/bill"},
                context=about("learner", person.pk, "remind", date=test.test_on,
                              learner_id=person.pk, test_id=test.pk),
            ))
    return items


def open_plans(cause):
    return (
        RecoveryPlan.objects.filter(cause=cause, closed_at=None)
        .select_related("breakdown__vehicle", "leave__instructor")
        .prefetch_related("items__lesson__draft")
    )


def plan_item(plan, key):
    return AttentionItem(
        key=key,
        kind=plan.cause,
        urgency="now",
        title=recovery.title(plan),
        detail=recovery.summary(plan),
        due_at=min(
            (item.lesson.starts_at for item in plan.items.all() if item.is_open), default=None
        ),
        action={
            "label": "Open Recovery Plan",
            "target": f"/office/recovery-plans/{plan.pk}",
        },
        context=about(
            "recovery_plan", plan.pk, "review", leave_id=plan.leave_id,
            waiting=recovery.is_anyone_waiting(plan),
            contacts_needed=_calls_owed(plan),
        ),
    )


def _calls_owed(plan):
    return sum(row["needs_call"] for row in recovery.plan_contacts(plan))


@attention_rule
def calls_after_a_plan():
    """Learners whose message failed still need a call, though nothing is left to move."""
    unsent = RecoveryPlan.objects.filter(
        messages__email_status__in=[Message.EmailStatus.FAILED, Message.EmailStatus.SKIPPED]
    ).select_related("breakdown__vehicle", "leave__instructor").prefetch_related("items__lesson__draft")
    items = []
    for plan in unsent.distinct():
        if _is_listed(plan):
            continue  # Its own item counts the calls
        owed = [row for row in recovery.plan_contacts(plan) if row["needs_call"]]
        if owed:
            names = ", ".join(row["learner"]["name"] for row in owed)
            items.append(AttentionItem(
                key=f"plan-contact:{plan.pk}",
                kind="plan-contact",
                urgency="now",
                title=f"Call {names} about a changed lesson",
                detail=f"{recovery.title(plan)}. Email could not be sent.",
                due_at=None,
                action={"label": "Open contact list", "target": f"/office/recovery-plans/{plan.pk}"},
                context=about("recovery_plan", plan.pk, "contact", contacts_needed=len(owed)),
            ))
    return items


def _is_listed(plan):
    if plan.closed_at:
        return False
    return plan.cause == RecoveryPlan.Cause.BREAKDOWN or any(
        item.is_open for item in plan.items.all()
    )


@attention_rule
def breakdown():
    return [
        plan_item(plan, f"breakdown:{plan.breakdown_id}")
        for plan in open_plans(RecoveryPlan.Cause.BREAKDOWN)
    ]


@attention_rule
def later_lessons_in_broken_vehicles():
    """Today's plan is separate from lessons on following days while a car remains out."""
    today = local_today()
    open_breakdowns = Breakdown.objects.filter(vehicle_id=OuterRef("pk"), returned_at__isnull=True)
    items = []
    for vehicle in Vehicle.objects.filter(Exists(open_breakdowns)):
        lessons = list(affected_lessons(vehicle, today))
        if not lessons:
            continue
        names = ", ".join(f"{lesson.person.name} ({timezone.localtime(lesson.starts_at, IST):%d %b})"
                          for lesson in lessons)
        items.append(AttentionItem(
            key=f"breakdown-later:{vehicle.pk}",
            kind="breakdown-later",
            urgency="soon",
            title=f"{vehicle.name} is still out for later lessons",
            detail=f"{len(lessons)} later lessons need Office to review: {names}.",
            due_at=lessons[0].starts_at,
            action={"label": "Review vehicle", "target": f"/office/vehicles/{vehicle.pk}"},
            context=about("vehicle", vehicle.pk, "conflicts",
                          date=timezone.localtime(lessons[0].starts_at, IST).date()),
        ))
    return items


@attention_rule
def absence():
    """Unlike a vehicle still out of service, leave needs nothing once its lessons are fixed."""
    return [
        plan_item(plan, f"absence:{plan.leave_id}")
        for plan in open_plans(RecoveryPlan.Cause.ABSENCE)
        if any(item.is_open for item in plan.items.all())
    ]


@attention_rule
def unplanned_lessons_during_leave():
    """Lessons during leave that no Recovery Plan covers, because a plan is only for its day."""
    items = []
    for leave in Leave.objects.filter(ends_at__gt=clock.now()).select_related("instructor"):
        planned = RecoveryItem.objects.filter(
            plan__leave=leave, plan__closed_at=None, applied_at=None
        )
        lessons = list(
            lessons_during(leave)
            .filter(ends_at__gt=clock.now())
            .exclude(pk__in=planned.values("lesson"))
            .select_related("person")
            .order_by("starts_at", "pk")
        )
        if not lessons:
            continue
        first = timezone.localtime(lessons[0].starts_at, IST)
        is_due_today = first.date() <= local_today()
        count = "1 lesson" if len(lessons) == 1 else f"{len(lessons)} lessons"
        items.append(
            AttentionItem(
                key=f"absence-later:{leave.pk}",
                kind="absence-later",
                urgency="now" if is_due_today else "soon",
                title=f"{leave.instructor.name} has {count} booked during leave",
                detail="; ".join(
                    f"{lesson.person.name}, "
                    f"{timezone.localtime(lesson.starts_at, IST):%-d %b %-I:%M %p}"
                    for lesson in lessons
                )
                + "."
                + (" Save the leave again to plan today's lessons." if is_due_today else ""),
                due_at=first,
                action={"label": "Review instructor", "target": "/office/instructors"},
                context=about("instructor", leave.instructor_id, "conflicts", date=first.date(),
                              leave_id=leave.pk),
            )
        )
    return items


@attention_rule
def unplaced_lessons():
    """A lesson that drafting couldn't place waits for Office until it is placed."""
    return [
        AttentionItem(
            key=f"unplaced-lesson:{row.pk}",
            kind="unplaced-lesson",
            urgency="now",
            title=(
                f"{row.draft.enrolment.person.name}'s lesson around "
                f"{row.ideal_day:%-d %b} couldn't be placed"
            ),
            detail="Drafting found no time that meets every Need. See the closest options.",
            due_at=unplaced.deadline(row),
            action={"label": "Place lesson", "target": f"/office/unplaced-lessons/{row.pk}"},
            context=about("unplaced_lesson", row.pk, "place", date=row.ideal_day,
                          learner_id=row.draft.enrolment.person_id),
        )
        for row in unplaced.outstanding(clock.now())
    ]


@attention_rule
def vehicle_due_dates():
    today = local_today()
    items = []
    for vehicle in Vehicle.objects.prefetch_related("due_dates").order_by("pk"):
        for kind, due_on in latest_dates(vehicle).items():
            if due_on is not None and due_on > today + timedelta(days=VEHICLE_NOTICE_DAYS):
                continue
            label = dict(VehicleDueDate.Kind.choices)[kind].upper()
            expired = due_on is None or due_on < today
            title = (
                f"{vehicle.name}'s {label} is missing"
                if due_on is None
                else f"{vehicle.name}'s {label} is {'overdue' if expired else 'running out'}"
            )
            detail = (
                f"{label} has no date on record."
                if due_on is None
                else f"{'Due' if kind == 'service' else 'Valid'} to {due_on.isoformat()}."
            )
            if kind != VehicleDueDate.Kind.SERVICE:
                lessons = affected_lessons(vehicle, due_on or today - timedelta(days=1))
                names = [
                    f"{lesson.person.name} (lesson {lesson.pk}, {timezone.localtime(lesson.starts_at, IST):%d %b %Y %I:%M %p})"
                    for lesson in lessons
                ]
                if names:
                    detail += " Affected lessons: " + ", ".join(names) + "."
            items.append(
                AttentionItem(
                    key=f"vehicle-{kind}:{vehicle.pk}",
                    kind=f"vehicle-{kind}",
                    urgency="now" if expired else "soon",
                    title=title,
                    detail=detail,
                    due_at=datetime.combine(due_on, time.max, IST) if due_on else None,
                    action={"label": "Review vehicle", "target": f"/office/vehicles/{vehicle.pk}"},
                    context=about("vehicle", vehicle.pk, "papers", paper=kind, date=due_on),
                )
            )
    return items


def _to_call(since):
    """When Office has to have called someone who is waiting to hear from us, and how urgent it is."""
    due_at = since + CALL_WITHIN
    return {"due_at": due_at, "urgency": "now" if due_at <= clock.now() else "soon"}


@attention_rule
def unfollowed_enquiries():
    items = []
    for person in first_call_due():
        call = _to_call(person.created_at)
        late = call["urgency"] == "now"
        items.append(
            AttentionItem(
                key=f"enquiry-follow-up:{person.pk}",
                kind="enquiry-follow-up",
                title=(
                    f"{person.name}'s enquiry needs a follow-up"
                    if late
                    else f"New website enquiry from {person.name}"
                ),
                detail=(
                    "Nobody has followed up within 24 hours."
                    if late
                    else "Nobody has spoken to them yet. Call them."
                ),
                action={
                    "label": "Record follow-up",
                    "target": f"/office/learners/enquiries/{person.pk}",
                },
                context=about("enquiry", person.pk, "follow-up"),
                **call,
            )
        )
    return items


@attention_rule
def repeat_enquiries():
    """Someone on record got in touch again. Left out while their first call is an item already."""
    rows = (
        RepeatEnquiry.objects.filter(handled_at=None)
        .exclude(person__in=first_call_due())
        .select_related("person")
        .annotate(enrolled=Exists(Enrolment.objects.filter(person=OuterRef("person"))))
    )
    return [
        AttentionItem(
            key=f"repeat-enquiry:{row.person_id}",
            kind="repeat-enquiry",
            title=f"{row.person.name} got in touch again",
            detail="They sent the website form. Call them, then mark it as handled.",
            action={
                "label": "Review and call",
                "target": f"/office/learners/{'' if row.enrolled else 'enquiries/'}{row.person_id}",
            },
            context=about("learner" if row.enrolled else "enquiry", row.person_id, "repeat"),
            **_to_call(row.created_at),
        )
        for row in rows
    ]


def _rank(item):
    """Someone waiting at the gate comes first, then the day's disruptions, then everything else."""
    if item.context and item.context["waiting"]:
        return 0
    return 1 if item.kind in RecoveryPlan.Cause.values else 2


def attention_items():
    items = [item for rule in _rules for item in rule()]
    return sorted(
        items,
        key=lambda item: (
            _rank(item),
            0 if item.urgency == "now" else 1,
            item.due_at is None,
            item.due_at or datetime.max.replace(tzinfo=IST),
            item.key,
        ),
    )
