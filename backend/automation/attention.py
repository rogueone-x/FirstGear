"""Attention rules are independent producers; registering a rule doesn't change another."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Exists, OuterRef, Subquery
from django.utils import timezone

from automation import recovery
from automation.models import RecoveryPlan
from common import clock
from config.school import VEHICLE_NOTICE_DAYS
from fleet.models import Vehicle, VehicleDueDate
from fleet.services import affected_lessons, latest_dates
from learners.models import Person
from licensing.models import Licence, RTOTest
from scheduling.models import UPCOMING, Lesson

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


def item(licence, *, kind, today, title, detail, action):
    return AttentionItem(
        key=f"{kind}:{licence.person_id}",
        kind=kind,
        urgency="now" if licence.expires_on <= today else "soon",
        title=title,
        detail=detail,
        due_at=datetime.combine(licence.expires_on, time.max, IST),
        action={"label": action, "target": "/office/learners"},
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
        )
        for licence in licences
    ]


@attention_rule
def driving_test_open():
    today = local_today()
    licences = current_licences(today).filter(
        issued_on__lte=today - timedelta(days=TEST_WAIT_DAYS),
        has_pending=False,
    )
    return [
        item(
            licence,
            kind="driving-test-open",
            today=today,
            title=(
                f"{licence.person.name} needs a valid learner's licence for a driving test"
                if licence.expires_on < today
                else f"{licence.person.name} can book a driving test"
            ),
            detail=(
                f"The learner's licence expired on {licence.expires_on.isoformat()}."
                if licence.expires_on < today
                else f"The test opened on {(licence.issued_on + timedelta(days=TEST_WAIT_DAYS)).isoformat()}."
            ),
            action="Review learner" if licence.expires_on < today else "Book driving test",
        )
        for licence in licences
    ]


@attention_rule
def breakdown():
    plans = (
        RecoveryPlan.objects.filter(closed_at=None)
        .select_related("breakdown__vehicle")
        .prefetch_related("items__lesson")
    )
    return [
        AttentionItem(
            key=f"breakdown:{plan.breakdown_id}",
            kind="breakdown",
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
        )
        for plan in plans
    ]


@attention_rule
def later_lessons_in_broken_vehicles():
    """Today's plan is separate from lessons on following days while a car remains out."""
    tomorrow = local_today() + timedelta(days=1)
    items = []
    for vehicle in Vehicle.objects.filter(breakdowns__returned_at=None).distinct():
        lessons = list(
            Lesson.objects.filter(
                vehicle=vehicle, status__in=UPCOMING, starts_at__date__gte=tomorrow
            ).select_related("person").order_by("starts_at", "pk")
        )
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
        ))
    return items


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
                )
            )
    return items


@attention_rule
def unfollowed_enquiries():
    now = clock.now()
    people = Person.objects.filter(
        enrolments__isnull=True,
        follow_ups__isnull=True,
        created_at__lte=now - timedelta(hours=24),
    )
    return [
        AttentionItem(
            key=f"enquiry-follow-up:{person.pk}",
            kind="enquiry-follow-up",
            urgency="now",
            title=f"{person.name}'s enquiry needs a follow-up",
            detail="Nobody has followed up within 24 hours.",
            due_at=person.created_at + timedelta(hours=24),
            action={
                "label": "Record follow-up",
                "target": f"/office/learners/enquiries/{person.pk}",
            },
        )
        for person in people
    ]


def attention_items():
    items = [item for rule in _rules for item in rule()]
    return sorted(
        items,
        key=lambda item: (
            0 if item.kind == "breakdown" else 1,
            0 if item.urgency == "now" else 1,
            item.due_at is None,
            item.due_at or datetime.max.replace(tzinfo=IST),
            item.key,
        ),
    )
