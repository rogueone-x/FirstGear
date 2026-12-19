"""Licence dates and validity shared by learner screens and future booking callers."""

from calendar import monthrange

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from common import clock
from common.errors import ApiError, invalid
from config.school import TEST_OPENS_AFTER
from learners.models import Person
from licensing.models import Licence


def today():
    return timezone.localtime(clock.now()).date()


def learner_expiry(issued_on):
    month_index = issued_on.year * 12 + issued_on.month - 1 + 6
    year, month = divmod(month_index, 12)
    month += 1
    return issued_on.replace(
        year=year, month=month, day=min(issued_on.day, monthrange(year, month)[1])
    )


def is_refresher(person):
    enrolment = (
        person.enrolments.filter(completed_at__isnull=True)
        .select_related("course")
        .order_by("-created_at", "-pk")
        .first()
    )
    return enrolment is not None and enrolment.course.is_refresher


def current_licence(person, *, refresher=None):
    if refresher is None:
        refresher = is_refresher(person)
    kind = "full" if refresher else "learners"
    return person.licences.filter(kind=kind).order_by("-issued_on", "-pk").first()


def _valid_on(licence, on_date):
    return licence is not None and licence.issued_on <= on_date <= licence.expires_on


def road_lessons_bookable(person, on_date=None):
    on_date = on_date or today()
    return _valid_on(current_licence(person), on_date)


def require_road_licence(person, on_date):
    """Call inside the booking transaction, for the lesson's local date (trials included)."""
    if not road_lessons_bookable(person, on_date):
        raise ApiError(409, "NEEDS_LICENCE", "A valid licence is needed before a road lesson.")


def licence_summary(person):
    day = today()
    refresher = is_refresher(person)
    licence = current_licence(person, refresher=refresher)
    opens_on = licence.issued_on + TEST_OPENS_AFTER if licence and not refresher else None
    days_left = (licence.expires_on - day).days if licence else None
    warning = None
    if days_left is not None:
        if days_left < 0:
            warning = "expired"
        elif days_left <= settings.LICENCE_EXPIRY_WARNING_DAYS:
            warning = "expiring"
    return {
        "licence": licence,
        "has_licence_track": not refresher,
        "earliest_driving_test_on": opens_on,
        "road_lessons_bookable": _valid_on(licence, day),
        "driving_test_eligible": bool(opens_on and opens_on <= day <= licence.expires_on),
        "days_until_expiry": days_left,
        "expiry_warning": warning,
        "reminders": licence.reminders.order_by("due_on", "pk") if licence else [],
    }


def licence_detail(person):
    from learning.practice import theory_ready

    return {
        "now": clock.now(),
        "theory_ready": theory_ready(person.pk),
        **licence_summary(person),
        "tests": person.rto_tests.select_related("lesson__instructor", "lesson__vehicle").order_by(
            "-test_on", "-pk"
        ),
    }


def record_licence(person, *, number, issued_on, kind="learners", expires_on=None):
    from scheduling.drafts import draft_locked_people
    from scheduling.lessons import release_expired_drafts

    release_expired_drafts(clock.now())
    with transaction.atomic():
        # Keep licence recording and the initial reservations together, including on retry.
        person = Person.objects.select_for_update().get(pk=person.pk)
        licence, created = _save_licence(person, number, issued_on, kind, expires_on)
        if current_licence(person) == licence:
            draft_locked_people([person], clock.now())
        return licence, created


def _save_licence(person, number, issued_on, kind, expires_on):
    if issued_on > today():
        raise invalid("The issue date cannot be in the future.", "issued_on")
    if is_refresher(person) and kind != "full":
        raise invalid("Refresher learners need a full licence, not a Licence Track.", "kind")
    if kind == "learners":
        calculated = learner_expiry(issued_on)
        if expires_on is not None and expires_on != calculated:
            raise invalid("A learner's licence expires six calendar months after issue.", "expires_on")
        expires_on = calculated
    elif expires_on is None or expires_on <= issued_on:
        raise invalid("Enter a full licence expiry date after its issue date.", "expires_on")
    licence = person.licences.filter(kind=kind).order_by("-issued_on", "-pk").first()
    created = licence is None
    if created:
        licence = Licence(person=person, kind=kind)
    dates_changed = not created and (licence.issued_on != issued_on or licence.expires_on != expires_on)
    licence.number = number
    licence.issued_on = issued_on
    licence.expires_on = expires_on
    licence.save()
    if dates_changed:
        # Keep delivered history; pending failures for the old dates must not appear current.
        licence.reminders.filter(sent_at__isnull=True).delete()
    return licence, created
