from django.db import transaction

from common import clock
from learners.models import Availability
from scheduling import engine
from scheduling.models import UPCOMING
from scheduling.services import IST


def profile(person):
    availability = list(person.availability.order_by("weekday", "from_time", "to_time", "kind"))
    unavailable = [
        engine.WeeklyHours(row.weekday, row.from_time, row.to_time)
        for row in availability if row.kind == "cant"
    ]
    warnings = []
    upcoming = person.lessons.filter(status__in=UPCOMING, starts_at__gt=clock.now())
    for lesson in upcoming.select_related("instructor").order_by("starts_at", "pk"):
        span = engine.Span(lesson.starts_at, lesson.ends_at)
        reasons = []
        if engine.overlaps_weekly_hours(span, unavailable, IST):
            reasons.append("LEARNER_AVAILABLE")
        if person.woman_instructor_must and not lesson.instructor.is_woman:
            reasons.append("WOMAN_INSTRUCTOR")
        if bool(person.pickup_address) != lesson.has_pickup:
            reasons.append("PICKUP_CHANGED")
        if reasons:
            warnings.append({
                "lesson_id": lesson.pk, "starts_at": lesson.starts_at,
                "ends_at": lesson.ends_at, "reasons": reasons,
            })
    return {
        "id": person.pk, "name": person.name, "phone": person.phone,
        "pickup_address": person.pickup_address,
        "woman_instructor_must": person.woman_instructor_must,
        "availability": availability, "lesson_warnings": warnings,
    }


@transaction.atomic
def save_profile(person, *, pickup_address, woman_instructor_must, availability):
    person = type(person).objects.select_for_update().get(pk=person.pk)
    fields = ["pickup_address", "woman_instructor_must"]
    if pickup_address != person.pickup_address:
        # The old area tag cannot describe the new address reliably.
        person.pickup_area = ""
        fields.append("pickup_area")
    person.pickup_address = pickup_address
    person.woman_instructor_must = woman_instructor_must
    person.save(update_fields=fields)
    person.availability.all().delete()
    Availability.objects.bulk_create(Availability(person=person, **row) for row in availability)
    return profile(person)
