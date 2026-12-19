"""Office records RTO appointments and results; scheduling owns their reservations."""

from django.db import IntegrityError, transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404

from common import clock
from common.errors import ApiError, invalid
from config.school import TEST_OPENS_AFTER
from learners.models import Person
from licensing import services
from licensing.models import RTOTest
from notifications.services import send_message
from scheduling import lessons
from scheduling.models import LessonStatus
from scheduling.services import IST


def book_test(person_id, *, kind, test_on=None, starts_at=None, result=None):
    try:
        with transaction.atomic():
            if kind == "driving":
                lessons.lock_test_resources()
            # Serialize attempt numbers and results across dates, including retries.
            person = get_object_or_404(Person.objects.select_for_update(no_key=True), pk=person_id)
            if services.is_refresher(person) or not person.enrolments.exists():
                raise invalid("This learner does not have a Licence Track.", "kind")
            tests = person.rto_tests.filter(kind=kind)
            if kind == "driving":
                return _book_driving_test(person, tests, starts_at)
            return _book_online_test(person, tests, test_on, result)
    except IntegrityError as exc:
        if not lessons.is_overlap(exc):
            raise
        raise _slot_taken() from exc
    except lessons.SlotTaken:
        raise _slot_taken() from None


NONE, RESERVED, REPLACEMENT_PENDING, CANCELLED = "none", "reserved", "replacement_pending", "cancelled"


def reservation(test):
    """Whether a pending driving test still has its car and instructor. None for any other test.

    It says nothing about why a replacement is pending, or who else a disruption affects.
    """
    if test.kind != "driving" or test.result != "pending":
        return None
    lesson = test.lesson
    if lesson is None:
        return NONE
    if lesson.status in (LessonStatus.CANCELLED_BY_LEARNER, LessonStatus.CANCELLED_BY_SCHOOL):
        return CANCELLED
    if lesson.ends_at <= clock.now():
        return RESERVED  # It has taken place, so nothing can disrupt it now
    disrupted = (
        any(item.is_open for item in lesson.recovery_items.filter(plan__closed_at=None))
        or lesson.vehicle.breakdowns.filter(returned_at=None).exists()
        or lesson.instructor.leave.filter(
            starts_at__lt=lesson.ends_at, ends_at__gt=lesson.starts_at
        ).exists()
    )
    return REPLACEMENT_PENDING if disrupted else RESERVED


def _check_licence_window(person, day):
    licence = services.current_licence(person, refresher=False)
    if not licence or not licence.issued_on + TEST_OPENS_AFTER <= day <= licence.expires_on:
        raise ApiError(
            409, "NEEDS_LICENCE",
            "Choose a test date from day 30 through the Learner's Licence expiry date.",
        )


def _new_attempt(person, tests, *, test_on, **details):
    previous = tests.aggregate(last=Max("attempt"))["last"] or 0
    return person.rto_tests.create(test_on=test_on, attempt=previous + 1, **details)


def _book_driving_test(person, tests, starts_at):
    day = starts_at.astimezone(IST).date()
    pending = tests.filter(result="pending").select_related("lesson").order_by("-pk").first()
    if pending and pending.lesson and pending.lesson.starts_at == starts_at:
        return pending, False
    if pending and (pending.lesson or pending.test_on != day):
        raise invalid("This learner already has a driving test booked.", "starts_at")
    if tests.filter(result="passed").exists():
        raise invalid("This learner has already passed the driving test.", "kind")

    _check_licence_window(person, day)
    if starts_at < clock.now():
        raise invalid("Enter a future driving test time.", "starts_at")
    lesson = lessons.reserve_test_lesson(
        person, starts_at, adding_test_reservation=pending.pk if pending else None
    )
    if pending:
        pending.lesson = lesson
        pending.save(update_fields=["lesson"])
        return pending, False
    return _new_attempt(person, tests, kind="driving", test_on=day, lesson=lesson), True


def repair_reservation(test_id):
    """Reserve a car again for a test whose reservation was cancelled, at the RTO's same time.

    The attempt and its appointment stay as they are. Only what is reserved for it changes.
    """
    try:
        with transaction.atomic():
            lessons.lock_test_resources()
            test = get_object_or_404(RTOTest, pk=test_id, kind="driving")
            person = Person.objects.select_for_update(no_key=True).get(pk=test.person_id)
            test = RTOTest.objects.select_related("lesson").get(pk=test_id)
            if test.result != "pending":
                raise invalid("A result has already been recorded for this attempt.")
            if reservation(test) != CANCELLED:
                raise invalid("Only a cancelled reservation can be made again.")
            starts_at = test.lesson.starts_at
            if starts_at <= clock.now():
                raise invalid("The appointment time has passed.")
            _check_licence_window(person, test.test_on)
            test.lesson = lessons.reserve_test_lesson(
                person, starts_at, adding_test_reservation=test.pk
            )
            test.save(update_fields=["lesson"])
            return test
    except IntegrityError as exc:
        if not lessons.is_overlap(exc):
            raise
        raise _slot_taken() from exc
    except lessons.SlotTaken:
        raise _slot_taken() from None


def _book_online_test(person, tests, test_on, result):
    existing = tests.filter(test_on=test_on).order_by("-pk").first()
    if existing:
        if result is not None:
            _save_result(existing, result)
        return existing, False
    if result is not None and test_on > services.today():
        raise invalid("The test has not taken place yet.", "test_on")
    return _new_attempt(
        person, tests, kind="learners", test_on=test_on, result=result or "pending"
    ), True


def _slot_taken():
    return ApiError(
        409, "SLOT_TAKEN",
        "The practised car, an instructor, or the learner cannot make that test time.",
    )


@transaction.atomic
def record_result(test_id, result):
    test = get_object_or_404(RTOTest, pk=test_id)
    Person.objects.select_for_update(no_key=True).get(pk=test.person_id)
    test = get_object_or_404(RTOTest.objects.select_related("lesson"), pk=test_id)
    _save_result(test, result)
    return test


def _save_result(test, result):
    if test.result == result:
        return
    if test.result != "pending":
        raise invalid("A result has already been recorded for this attempt.", "result")
    if test.test_on > services.today() or (test.lesson and test.lesson.starts_at > clock.now()):
        raise invalid("The test has not taken place yet.", "result")
    if test.lesson_id:
        lessons.complete_test_lesson(test.lesson_id)
        test.lesson.refresh_from_db(fields=["status"])
    test.result = result
    test.save(update_fields=["result"])
    if test.kind == "driving" and result == "passed":
        send_message(
            person=test.person, kind="driving-pass", subject="You passed your driving test!",
            body="Congratulations! Reply with a review of your lessons or ask Office about the Refresher course.",
        )
