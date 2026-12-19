"""Lessons that drafting couldn't place: which still wait for Office, and placing them by hand."""

from dataclasses import replace
from datetime import datetime, time

from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone

from common import clock
from common.errors import ApiError
from config.school import MOST_NEAR_MISSES
from learners.models import Person
from scheduling import engine, lessons, services
from scheduling.engine import Need
from scheduling.models import CourseDraft, Lesson, LessonKind, LessonStatus, UnplacedLesson

# What each Need means for Office, who has to explain it to a learner or an instructor.
IN_WORDS = {
    Need.INSTRUCTOR_FREE: "{instructor} is already teaching someone else then.",
    Need.VEHICLE_FREE: "{vehicle} is already in use then.",
    Need.LEARNER_FREE: "{learner} already has a lesson then.",
    Need.ONE_A_DAY: "{learner} already has a lesson or driving test that day.",
    Need.VEHICLE_FIT: "{vehicle} is out of service, or its papers have run out.",
    Need.INSTRUCTOR_QUALIFIED: "{instructor} doesn't teach this kind of vehicle.",
    Need.INSTRUCTOR_ON_SHIFT: "{instructor} isn't on shift then, or is on a break or leave.",
    Need.WOMAN_INSTRUCTOR: "{learner} must have a woman instructor, and {instructor} isn't one.",
    Need.LEARNER_AVAILABLE: "It's at a time {learner} said they can't do.",
    Need.LICENCE_VALID: "{learner} has no valid licence that day.",
}


def _left_to_place(enrolment, now):
    """How many lessons the learner has left to schedule, not counting one that has started but that
    its instructor hasn't marked yet.
    """
    unmarked = enrolment.lessons.filter(
        kind=LessonKind.COURSE, status=LessonStatus.CONFIRMED, uses_lesson=False, starts_at__lt=now
    ).count()
    return max(0, lessons.course_counts(enrolment, now)[1] - unmarked)


def outstanding(now):
    """The unplaced lessons that Office has still to place, soonest first.

    Its draft has to be the learner's latest, and held or accepted, not lapsed. And a learner
    who has booked lessons for herself has that many fewer left to place.
    """
    newer_draft = CourseDraft.objects.filter(
        enrolment=OuterRef("draft__enrolment"), pk__gt=OuterRef("draft_id")
    )
    rows = (
        UnplacedLesson.objects.filter(placed_at=None, draft__enrolment__completed_at=None)
        .filter(Q(draft__accepted_at__isnull=False) | Q(draft__expires_at__gt=now))
        .filter(~Exists(newer_draft))
        .select_related("draft__enrolment__person")
        .order_by("ideal_day", "pk")
    )
    room, waiting = {}, []
    for row in rows:
        enrolment = row.draft.enrolment
        if enrolment.pk not in room:
            room[enrolment.pk] = _left_to_place(enrolment, now)
        if room[enrolment.pk] > 0:
            room[enrolment.pk] -= 1
            waiting.append(row)
    return waiting


def _check_waiting(row, now):
    """Refuse a lesson that is placed already, or whose draft has lapsed or been replaced."""
    draft = row.draft
    if draft.enrolment.completed_at is not None:
        raise ApiError(409, "NO_LESSONS_LEFT", "There are no course lessons left to place.")
    if row.placed_at is not None:
        raise ApiError(409, "ALREADY_EXISTS", "This lesson has already been placed.")
    lapsed = draft.accepted_at is None and draft.expires_at <= now
    if lapsed or draft.enrolment.drafts.filter(pk__gt=draft.pk).exists():
        raise ApiError(
            409,
            "DRAFT_LAPSED",
            "This course draft has lapsed or been replaced. If the learner has no new one, "
            "draft the course again from Learners.",
        )


def deadline(row):
    """When Office has to act: before the draft lapses, or once it is accepted, before the day the
    lesson was meant for is over.
    """
    if row.draft.accepted_at is None:
        return row.draft.expires_at
    return datetime.combine(row.ideal_day, time.max, services.IST)


def details(unplaced_id, now):
    """What Office sees when it opens the item: who, and where the lesson could go instead."""
    row = get_object_or_404(
        UnplacedLesson.objects.select_related("draft__enrolment__person"), pk=unplaced_id
    )
    _check_waiting(row, now)
    person = row.draft.enrolment.person
    return {
        "id": row.pk,
        "learner": services.ref(person),
        "phone": person.phone,
        "ideal_day": row.ideal_day,
        "deadline": deadline(row),
        "draft_state": "held" if row.draft.accepted_at is None else "accepted",
        "options": _closest(row, now),
    }


def place(unplaced_id, *, user, instructor_id, vehicle_id, starts_at, reason, override=()):
    """Place the lesson where Office chose, which has agreed with the learner any Need in `override`.

    Only Needs that Office may override can be broken, and only those named. The new lesson is
    marked as the school's, so that its learner can move or cancel it free of charge.
    """
    day = starts_at.astimezone(services.IST).date()
    now = clock.now()
    lessons.release_expired_drafts(now)
    try:
        with transaction.atomic():
            row = get_object_or_404(
                UnplacedLesson.objects.select_for_update(of=("self",)).select_related(
                    "draft__enrolment"
                ),
                pk=unplaced_id,
            )
            # As booking does: this learner's allowance first, then the day's timetable.
            person = Person.objects.select_for_update().get(pk=row.draft.enrolment.person_id)
            # Read again, as the learner may have accepted the draft while this waited for the lock.
            row.draft = CourseDraft.objects.select_related("enrolment__course").get(pk=row.draft_id)
            enrolment = row.draft.enrolment
            now = clock.now()
            _check_waiting(row, now)
            lessons.lock_days([day])
            request, school = _search(row, now, person, first=day, last=day)
            if not _left_to_place(enrolment, school.now):
                raise ApiError(409, "NO_LESSONS_LEFT", "There are no course lessons left to place.")
            option = engine.check_slot(
                engine.Slot(request, instructor_id, vehicle_id, starts_at),
                school,
                engine.OVERRIDABLE.intersection(override),
            )
            if option is None:
                raise lessons.SlotTaken()
            # Their draft is still held for them to review. Once they have accepted it, so is this.
            held = row.draft.accepted_at is None
            lesson = Lesson.objects.create(
                person=person,
                enrolment=enrolment,
                draft=row.draft,
                instructor_id=instructor_id,
                vehicle_id=vehicle_id,
                kind=LessonKind.COURSE,
                status=LessonStatus.DRAFTED if held else LessonStatus.CONFIRMED,
                starts_at=option.starts_at,
                ends_at=option.ends_at,
                has_pickup=request.has_pickup,
                changed_by_school=True,
            )
            row.lesson, row.placed_at, row.placed_by = lesson, school.now, user
            row.reason, row.overridden = reason, list(option.breaks)
            row.save(update_fields=["lesson", "placed_at", "placed_by", "reason", "overridden"])
            left, _ = lessons.course_counts(enrolment, school.now)
            number = None if held else enrolment.included_lessons - left + 1
            return lessons.lesson_data(lesson, school.now, number)
    except IntegrityError as exc:
        if not lessons.is_overlap(exc):
            raise
        raise lessons.SlotTaken() from exc


def _search(row, now, person=None, *, first=None, last=None):
    """The request for this lesson, for the days that drafting searched, and the school as it is now.

    Days that have passed since then are left out, and the day it was meant for moves up to today.
    """
    draft = row.draft
    enrolment = draft.enrolment
    today = timezone.localtime(now, services.IST).date()
    ideal = max(today, row.ideal_day)
    first, last = first or max(today, row.first_day), last or row.last_day
    request = services.course_request(person or enrolment.person, enrolment, first, last)
    request = replace(
        request,
        ideal_day=ideal,
        # A held lesson has to start once the learner has had the day to review it.
        not_before=None if draft.accepted_at else draft.expires_at,
    )
    return request, services.load_school(first, last, now=now)


def _closest(row, now):
    """Where the lesson could go: a slot that has come free since drafting, or else the near misses."""
    request, school = _search(row, now)
    name = row.draft.enrolment.person.name
    slots = engine.find_slots(request, school)
    free = {}
    for option in slots.options:  # One for each instructor and time, as a learner's free times are
        free.setdefault((option.starts_at, option.instructor.id), option)
    places = [_as_free_slot(option) for option in free.values()][:MOST_NEAR_MISSES]
    return [
        {
            "instructor": _ref(miss.instructor),
            "vehicle": _ref(miss.vehicle),
            "starts_at": miss.starts_at,
            "ends_at": miss.ends_at,
            "breaks": [_broken(need, name, miss) for need in miss.breaks],
            "can_choose": all(need in engine.OVERRIDABLE for need in miss.breaks),
        }
        for miss in [*places, *slots.closest]
    ]


def _as_free_slot(option):
    """A free slot, as something that breaks nothing."""
    return engine.NearMiss(option.instructor, option.vehicle, option.starts_at, option.ends_at, [])


def _ref(resource):
    return {"id": str(resource.id), "name": resource.name}


def _broken(need, learner, miss):
    text = IN_WORDS[need].format(
        learner=learner, instructor=miss.instructor.name, vehicle=miss.vehicle.name
    )
    return {"need": need, "text": text, "can_override": need in engine.OVERRIDABLE}
