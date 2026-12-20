import re
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404

from common import clock
from common.errors import ApiError, invalid
from crm.models import FollowUp, RepeatEnquiry
from learners.models import Person
from scheduling.lessons import lesson_data
from scheduling.models import LessonKind
from scheduling.services import IST

CALL_WITHIN = timedelta(hours=24)


def normalise_phone(phone):
    if not re.fullmatch(r"[+0-9 ().-]+", phone):
        raise invalid("Enter a valid Indian phone number.", field="phone")
    cleaned = re.sub(r"[ ().-]", "", phone)
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:]
    elif cleaned.startswith("0091"):
        cleaned = cleaned[4:]
    elif cleaned.startswith("91") and len(cleaned) in (12, 13):
        cleaned = cleaned[2:]
    if cleaned.startswith("0") and len(cleaned) == 11:
        cleaned = cleaned[1:]
    digits = cleaned
    if len(digits) != 10 or not digits.isascii() or not digits.isdigit():
        raise invalid("Enter a valid Indian phone number.", field="phone")
    return f"+91{digits}"


def person_details(person):
    now = clock.now()
    trial = (
        person.lessons.filter(kind=LessonKind.TRIAL)
        .select_related("person", "instructor", "vehicle")
        .order_by("pk")
        .first()
    )
    return {
        "id": str(person.pk),
        "name": person.name,
        "phone": person.phone,
        "email": person.email,
        "source": person.source,
        "wants": person.wants,
        "self_reported_licence_status": person.self_reported_licence_status,
        "pickup_address": person.pickup_address,
        "is_enquiry": not person.enrolments.exists(),
        "has_full_licence": person.licences.filter(
            kind="full", issued_on__lte=now.astimezone(IST).date(),
            expires_on__gte=now.astimezone(IST).date(),
        ).exists(),
        "created_at": person.created_at,
        "today": now.astimezone(IST).date(),
        "trial_lesson": lesson_data(trial, now, None) if trial else None,
        "follow_ups": [
            follow_up_details(row)
            for row in person.follow_ups.select_related("by_user").order_by("created_at", "pk")
        ],
        "repeats": [
            repeat_details(row)
            for row in person.repeat_enquiries.select_related("handled_by").order_by("pk")
        ],
    }


def repeat_details(row):
    return {
        "id": str(row.pk),
        "name": row.name,
        "email": row.email,
        "wants": row.wants,
        "self_reported_licence_status": row.self_reported_licence_status,
        "created_at": row.created_at,
        "handled_at": row.handled_at,
        "handled_by": row.handled_by.email if row.handled_by else None,
        "note": row.note,
    }


def follow_up_details(row):
    return {
        "id": str(row.pk),
        "note": row.note,
        "by": {"id": str(row.by_user_id), "email": row.by_user.email},
        "created_at": row.created_at,
    }


def duplicate(person):
    from crm.serializers import EnquirySerializer

    raise ApiError(
        409,
        "ALREADY_EXISTS",
        "A person with that phone number already exists.",
        options=[EnquirySerializer(person_details(person)).data],
    )


def create_enquiry(data):
    data = {**data, "phone": normalise_phone(data["phone"])}
    existing = Person.objects.filter(phone=data["phone"]).first()
    if existing:
        duplicate(existing)
    try:
        with transaction.atomic():
            person = Person.objects.create(**data)
    except IntegrityError:
        existing = Person.objects.filter(phone=data["phone"]).first()
        if existing is None:
            raise
        duplicate(existing)
    return person_details(person)


def get_person(person_id):
    return get_object_or_404(Person, pk=person_id)


def follow_up(person_id, user, note):
    with transaction.atomic():
        person = get_object_or_404(Person.objects.select_for_update(), pk=person_id)
        settle_first_call(person, user)
        row = FollowUp.objects.create(person=person, by_user=user, note=note)
    return follow_up_details(row)


def first_call_due():
    """People whose first call is an Attention Item. From the website, nobody has spoken to them."""
    return Person.objects.filter(
        Q(source="website") | Q(created_at__lte=clock.now() - CALL_WITHIN),
        enrolments__isnull=True,
        follow_ups__isnull=True,
    )


def settle_first_call(person, user):
    """The first call also answers anything sent again while waiting for it. Call it beforehand."""
    if first_call_due().filter(pk=person.pk).exists():
        person.repeat_enquiries.filter(handled_at=None).update(
            handled_at=clock.now(), handled_by=user
        )


def receive_from_website(data):
    """Record a public enquiry. Says nothing about whether the phone number was already known."""
    with transaction.atomic():
        person, created = Person.objects.get_or_create(
            phone=data["phone"], defaults={**data, "source": "website"}
        )
        if created:
            return
        Person.objects.select_for_update().get(pk=person.pk)
        waiting = person.repeat_enquiries.filter(handled_at=None).first()
        since = waiting.created_at if waiting else clock.now()
        if waiting:
            # A new row, so that Office can't handle details it hasn't seen.
            waiting.delete()
        details = {key: value for key, value in data.items() if key != "phone"}
        RepeatEnquiry.objects.create(person=person, created_at=since, **details)


def handle_repeat(person_id, repeat_id, user, note):
    with transaction.atomic():
        person = get_object_or_404(Person.objects.select_for_update(), pk=person_id)
        row = person.repeat_enquiries.select_related("handled_by").filter(pk=repeat_id).first()
        if row is None:
            raise ApiError(
                409, "CHANGED", "They have been in touch again since. Check the new details."
            )
        if row.handled_at is None:
            row.handled_at, row.handled_by, row.note = clock.now(), user, note
            row.save(update_fields=["handled_at", "handled_by", "note"])
    return repeat_details(row)
