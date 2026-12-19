from django.db.models import Exists, OuterRef, Subquery

from common.errors import invalid
from learning import readiness
from learning.models import ChecklistItem, Level, Skill, SkillRating
from scheduling.models import Lesson, LessonStatus


def record_ratings(lesson, ratings):
    if not ratings:
        return
    ids = {row["skill_id"] for row in ratings}
    if len(ids) != len(ratings):
        raise invalid("Rate each skill only once.", field="ratings")
    if Skill.objects.filter(pk__in=ids, vehicle_type=lesson.vehicle.type).count() != len(ids):
        raise invalid("Choose skills for this vehicle type.", field="ratings")
    SkillRating.objects.bulk_create([SkillRating(lesson=lesson, **row) for row in ratings])


def current_levels(person_ids):
    # PostgreSQL DISTINCT ON picks one rating per learner and skill, even on a frozen clock.
    latest = (
        SkillRating.objects.filter(
            lesson__person_id__in=person_ids, lesson__status=LessonStatus.COMPLETED
        )
        .order_by("lesson__person_id", "skill_id", "-created_at", "-pk")
        .distinct("lesson__person_id", "skill_id")
        .values_list("lesson__person_id", "skill_id", "rating")
    )
    return {(person, skill): rating for person, skill, rating in latest}


def ordered_skills(person_id, catalog, levels):
    rows = [
        {
            "id": str(skill.pk),
            "name": skill.name,
            "vehicle_type": skill.vehicle_type,
            "rating": levels.get((person_id, skill.pk)),
        }
        for skill in catalog
    ]
    order = [*Level.values, None]
    return sorted(rows, key=lambda row: order.index(row["rating"]))


def with_handover(lessons):
    previous = Lesson.objects.filter(
        person_id=OuterRef("person_id"),
        status=LessonStatus.COMPLETED,
        starts_at__lt=OuterRef("starts_at"),
    )
    notes = previous.exclude(note="").order_by("-starts_at", "-pk")
    return lessons.annotate(
        new_to_you=~Exists(previous.filter(instructor_id=OuterRef("instructor_id"))),
        last_note=Subquery(notes.values("note")[:1]),
    )


def lesson_skills(lessons):
    """Load all current levels for the day together."""
    people = {lesson.person_id for lesson in lessons}
    if not people:
        return {}
    levels = current_levels(people)
    catalog = list(Skill.objects.order_by("position"))
    result = {}
    for lesson in lessons:
        skills = [skill for skill in catalog if skill.vehicle_type == lesson.vehicle.type]
        result[lesson.pk] = ordered_skills(lesson.person_id, skills, levels)
    return result


def progress(person_id, instructor_id=None):
    levels = current_levels([person_id])
    catalog = Skill.objects.order_by("vehicle_type", "position")
    notes = (
        Lesson.objects.filter(person_id=person_id, status=LessonStatus.COMPLETED)
        .exclude(note="")
        .select_related("instructor")
        .order_by("-starts_at", "-pk")
    )
    return {
        "test_ready": readiness.status(person_id, instructor_id, levels),
        "checklist": ChecklistItem.objects.filter(
            enrolment__person_id=person_id, enrolment__completed_at=None
        ).order_by("pk"),
        "skills": [row for row in ordered_skills(person_id, catalog, levels) if row["rating"]],
        "notes": [
            {
                "instructor": lesson.instructor.name,
                "starts_at": lesson.starts_at,
                "note": lesson.note,
            }
            for lesson in notes
        ],
    }
