"""Reserve, review and confirm a course using the same Needs as individual bookings."""

from dataclasses import replace
from datetime import date, timedelta

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from common import clock
from common.errors import ApiError, invalid, not_allowed, not_found
from config.school import DRAFT_HOLD
from learners.models import Person
from licensing.services import current_licence
from scheduling import engine, lessons, services
from scheduling.models import UPCOMING, Lesson, LessonKind, LessonStatus
from scheduling.serializers import OptionSerializer


def _local_day(at):
    return at.astimezone(services.IST).date()


def _latest(enrolment):
    return enrolment.drafts.order_by("-pk").first() if enrolment else None


def _status(draft, now):
    if draft is None:
        return "none"
    if draft.accepted_at is not None:
        return "accepted"
    return "lapsed" if draft.expires_at <= now else "ready"


def _road_notice(person, enrolment, today):
    if enrolment is None:
        return None
    refresher = enrolment.course.is_refresher
    licence = current_licence(person, refresher=refresher)
    if licence and licence.issued_on <= today <= licence.expires_on:
        return None
    if licence:
        return "Road lessons need a valid licence. Contact Office to update your licence details."
    if refresher:
        return "Road lessons need a full licence. Ask Office to record yours."
    return (
        "Road lessons open once Office records your Learner's Licence. "
        "Prepare for your learner's licence test, then give Office your licence details."
    )


def draft_data(person, now):
    enrolment = services.active_enrolment(person)
    draft = _latest(enrolment)
    status = _status(draft, now)
    today = _local_day(now)
    _, remaining = lessons.course_counts(enrolment, now)
    scheduled = []
    if status == "ready":
        scheduled = [
            lessons.lesson_data(lesson, now, None)
            for lesson in draft.lessons.filter(status=LessonStatus.DRAFTED)
            .select_related("person", "instructor", "vehicle")
            .order_by("starts_at", "pk")
        ]
    return {
        "id": str(draft.pk) if draft else None,
        "learner": services.ref(person),
        "status": status,
        "expires_at": draft.expires_at if draft else None,
        "today": today,
        "lessons": scheduled,
        "still_to_schedule": remaining,
        "road_lesson_notice": _road_notice(person, enrolment, today),
    }


def home_draft(person, now):
    enrolment = services.active_enrolment(person)
    draft = _latest(enrolment)
    return {
        "drafted_lessons": (
            draft.lessons.filter(status=LessonStatus.DRAFTED).count()
            if _status(draft, now) == "ready"
            else 0
        ),
        "road_lesson_notice": _road_notice(person, enrolment, _local_day(now)),
    }


def draft_locked_people(people, now):
    """Create missing drafts after the caller locks all people in id order."""
    today = _local_day(now)
    expires_at = now + DRAFT_HOLD
    drafts, requests = {}, []
    for person in people:
        enrolment = services.active_enrolment(person)
        if enrolment is None or _status(_latest(enrolment), now) == "ready":
            continue
        _, remaining = lessons.course_counts(enrolment, now)
        licence = current_licence(person, refresher=enrolment.course.is_refresher)
        if not remaining or not licence or not licence.issued_on <= today <= licence.expires_on:
            continue
        draft = enrolment.drafts.create(created_at=now, expires_at=expires_at)
        drafts[person.pk] = draft
        occupied = {
            _local_day(starts_at)
            for starts_at in person.lessons.without_expired_drafts(now)
            .filter(status__in=UPCOMING, ends_at__gt=now)
            .values_list("starts_at", flat=True)
        }
        request = services.course_request(person, enrolment, today, today)
        requests.extend(
            engine.draft_requests(
                replace(request, not_before=expires_at), remaining, today, licence.expires_on, occupied
            )
        )
    if not requests:
        return
    days = {
        request.first_day + timedelta(days=offset)
        for request in requests
        for offset in range((request.last_day - request.first_day).days + 1)
    }
    lessons.lock_days(days)
    school = services.load_school(min(days), max(days), now=now)
    reserved = []
    for placement in engine.place_together(requests, school, best_only=True):
        if placement.chosen is None:
            continue
        request, option = placement.request, placement.chosen
        draft = drafts[request.learner.id]
        reserved.append(Lesson(
            person_id=request.learner.id,
            enrolment_id=draft.enrolment_id,
            draft=draft,
            instructor_id=option.instructor.id,
            vehicle_id=option.vehicle.id,
            kind=LessonKind.COURSE,
            status=LessonStatus.DRAFTED,
            starts_at=option.starts_at,
            ends_at=option.ends_at,
            has_pickup=request.has_pickup,
        ))
    Lesson.objects.bulk_create(reserved)


def draft_batch(learner_ids):
    now = clock.now()
    lessons.release_expired_drafts(now)
    with transaction.atomic():
        people = Person.objects.order_by("pk").select_for_update().in_bulk(learner_ids)
        if len(people) != len(learner_ids):
            raise not_found()
        draft_locked_people(people.values(), now)
        return [draft_data(people[pk], now) for pk in learner_ids]


def _lapsed():
    return ApiError(409, "DRAFT_LAPSED", "This draft has lapsed. Ask Office to draft it again.")


def _slot_taken(lesson, near):
    day = max(_local_day(near), _local_day(clock.now()))
    last_day = day + min(timedelta(days=6), date.max - day)
    choices = services.free_times(
        lesson.person_id, day, last_day, replacing=lesson.pk, near=near
    )
    return ApiError(
        409, "SLOT_TAKEN", "That time is no longer available. Choose another time.",
        options=OptionSerializer(choices.options, many=True).data[:3],
    )


@transaction.atomic
def accept(learner_id, draft_id=None):
    person = get_object_or_404(Person.objects.select_for_update(), pk=learner_id)
    enrolment = services.active_enrolment(person)
    draft = _latest(enrolment)
    now = clock.now()
    if draft is None:
        raise not_found()
    if (draft_id is not None and draft.pk != draft_id) or _status(draft, now) == "lapsed":
        raise _lapsed()
    if draft.accepted_at is not None:
        return draft_data(person, now)
    scheduled = list(
        draft.lessons.filter(status=LessonStatus.DRAFTED)
        .select_related("person", "enrolment__course", "vehicle", "draft")
        .order_by("pk").select_for_update(of=("self",))
    )
    days = [_local_day(lesson.starts_at) for lesson in scheduled]
    lessons.lock_days(days)
    now = clock.now()
    if draft.expires_at <= now:
        raise _lapsed()
    if not scheduled:
        raise invalid("There are no drafted lessons to accept.")
    school = services.load_school(min(days), max(days), now=now)
    for lesson, day in zip(scheduled, days, strict=True):
        request = services.replacement_request(lesson, day, day)
        picked = engine.Slot(request, lesson.instructor_id, lesson.vehicle_id, lesson.starts_at)
        if not engine.check_slot(picked, school):
            raise _slot_taken(lesson, lesson.starts_at)
    draft.lessons.filter(pk__in=[lesson.pk for lesson in scheduled]).update(
        status=LessonStatus.CONFIRMED
    )
    draft.accepted_at = now
    draft.save(update_fields=["accepted_at"])
    return draft_data(person, now)


def move(lesson_id, user, learner_id, instructor_id, vehicle_id, starts_at):
    now = clock.now()
    lessons.release_expired_drafts(now)
    lesson = None
    try:
        with transaction.atomic():
            person_id = get_object_or_404(Lesson.objects.only("person_id"), pk=lesson_id).person_id
            if learner_id is not None and person_id != learner_id:
                raise not_allowed()
            Person.objects.select_for_update().get(pk=person_id)
            lesson = get_object_or_404(
                Lesson.objects.select_related("person", "enrolment__course", "draft", "vehicle")
                .select_for_update(of=("self",)),
                pk=lesson_id,
            )
            if lesson.status != LessonStatus.DRAFTED or not lesson.draft:
                raise invalid("Only a drafted course lesson can be changed here.")
            day = _local_day(starts_at)
            lessons.lock_days([_local_day(lesson.starts_at), day])
            now = clock.now()
            if lesson.draft.expires_at <= now:
                raise _lapsed()
            if now >= lesson.starts_at or (
                now > lesson.starts_at - lessons.CUTOFF and not lesson.changed_by_school
            ):
                raise ApiError(409, "PAST_CUTOFF", "It is too late to change this lesson.")
            request = services.replacement_request(lesson, day, day)
            school = services.load_school(day, day, now=now)
            option = engine.check_slot(engine.Slot(request, instructor_id, vehicle_id, starts_at), school)
            if option is None:
                raise lessons.SlotTaken()
            lessons.move_lesson(lesson, option, user, reason="Draft time changed")
            return lessons.lesson_data(lesson, now, None)
    except lessons.SlotTaken:
        raise _slot_taken(lesson, starts_at) from None
    except IntegrityError as error:
        if not lessons.is_overlap(error):
            raise
        raise _slot_taken(lesson, starts_at) from error
