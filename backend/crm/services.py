import re

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from common import clock
from common.errors import ApiError, invalid
from crm.models import FollowUp
from learners.models import Person
from scheduling.lessons import lesson_data
from scheduling.models import LessonKind
from scheduling.services import IST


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
    person = get_person(person_id)
    return follow_up_details(FollowUp.objects.create(person=person, by_user=user, note=note))
