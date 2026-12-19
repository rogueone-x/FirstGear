import secrets

from django.conf import settings
from django.db import transaction

from common import clock
from common.errors import ApiError
from finance.services import bill
from learners.models import Person, ShareLink
from learning.models import Skill
from learning.services import current_levels, ordered_skills
from scheduling.lessons import course_counts
from scheduling.services import active_enrolment


def url(link):
    return f"{settings.APP_URL}/p/{link.token}" if link else None


@transaction.atomic
def change_link(person_id, *, create):
    Person.objects.select_for_update().get(pk=person_id)
    ShareLink.objects.filter(person_id=person_id, turned_off_at=None).update(turned_off_at=clock.now())
    if create:
        return url(ShareLink.objects.create(person_id=person_id, token=secrets.token_urlsafe(32)))


def preview(person, skills):
    left, _ = course_counts(active_enrolment(person), clock.now())
    return {
        "first_name": person.name.split()[0],
        "lessons_left": left,
        "balance_due_paise": max(0, bill(person)["balance_paise"]),
        "skills": [{"name": row["name"], "rating": row["rating"]} for row in skills if row["rating"]],
    }


def sharing(person, skills):
    link = ShareLink.objects.filter(person=person, turned_off_at=None).first()
    return {"url": url(link), "preview": preview(person, skills)}


def shared(token):
    link = ShareLink.objects.select_related("person").filter(token=token, turned_off_at=None).first()
    if not link:
        raise ApiError(410, "LINK_INACTIVE", "This link is no longer active")
    catalog = Skill.objects.order_by("vehicle_type", "position")
    skills = ordered_skills(link.person_id, catalog, current_levels([link.person_id]))
    return preview(link.person, skills)
