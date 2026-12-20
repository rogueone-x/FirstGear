from django.db import transaction
from django.shortcuts import get_object_or_404

from accounts import invitations
from common import clock
from common.errors import ApiError, invalid
from courses.models import Course, Enrolment
from crm.services import settle_first_call
from finance.services import joining_payment
from learners.models import Person
from learning.checklist import create_checklists
from licensing.services import road_lessons_bookable, today
from scheduling.drafts import draft_locked_people
from scheduling.lessons import release_expired_drafts


def enrol(person_id, office, course, email=None, lessons=None, payment_method=None):
    now = clock.now()
    release_expired_drafts(now)
    with transaction.atomic():
        person = get_object_or_404(Person.objects.select_for_update(), pk=person_id)
        if person.enrolments.exists():
            raise ApiError(409, "ALREADY_EXISTS", "Already enrolled.")
        if not person.email and not email:
            raise invalid("Enter an email address.", field="email")
        if email:
            person.email = email
            person.save(update_fields=["email"])
        selected = Course.objects.filter(code=course).first()
        if not selected:
            raise invalid("Choose a course.", field="course")
        if selected.is_refresher != (lessons is not None):
            raise invalid("Choose a lesson count for Refresher only.", field="lessons")
        if selected.price_paise * (lessons or 1) > 2147483647:
            raise invalid("Choose fewer lessons.", field="lessons")
        if selected.is_refresher and not person.licences.filter(
            kind="full", issued_on__lte=today(), expires_on__gte=today()
        ).exists():
            raise invalid("Record a valid full licence first.", field="course")
        user = invitations.create_login(person)
        settle_first_call(person, office)
        row = Enrolment.objects.create(
            person=person, course=selected, price_paise=selected.price_paise * (lessons or 1),
            included_lessons=lessons or selected.included_lessons,
        )
        create_checklists([row])
        if payment_method:
            joining_payment(row, payment_method, office)
        if road_lessons_bookable(person):
            draft_locked_people([person], now)
    return {"id": row.pk, "price_paise": row.price_paise, "included_lessons": row.included_lessons,
            "email_sent": invitations.invite(user)}
