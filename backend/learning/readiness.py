from django.db import transaction

from common import clock
from common.errors import not_allowed
from courses.models import Enrolment
from learning.models import DrivingReadiness, Level, Skill
from scheduling.models import LessonKind, LessonStatus


def active(person_id):
    return Enrolment.objects.filter(person_id=person_id, completed_at=None).order_by("-created_at", "-pk")


def taught(row, instructor_id):
    return bool(row and instructor_id and row.lessons.filter(
        instructor_id=instructor_id, kind__in=[LessonKind.COURSE, LessonKind.EXTRA],
        status=LessonStatus.COMPLETED,
    ).exists())


def status(person_id, instructor_id, levels):
    row = active(person_id).select_related("course").first()
    if not row:
        return None
    confirmation = DrivingReadiness.objects.filter(enrolment=row).select_related("instructor").first()
    skills = list(Skill.objects.filter(vehicle_type=row.course.vehicle_type).values_list("pk", flat=True))
    suggested = bool(skills) and not confirmation and all(
        levels.get((person_id, skill)) in (Level.GETTING_THERE, Level.CONFIDENT) for skill in skills
    )
    return {
        "suggested": suggested,
        "can_change": taught(row, instructor_id),
        "confirmed_by": confirmation.instructor.name if confirmation else None,
        "confirmed_at": confirmation.confirmed_at if confirmation else None,
    }


@transaction.atomic
def set_ready(person_id, instructor_id, confirmed):
    row = active(person_id).select_for_update().first()
    if not taught(row, instructor_id):
        raise not_allowed()
    if confirmed:
        DrivingReadiness.objects.get_or_create(enrolment=row, defaults={
            "instructor_id": instructor_id, "confirmed_at": clock.now(),
        })
    else:
        DrivingReadiness.objects.filter(enrolment=row).delete()
