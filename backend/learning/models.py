from django.db import models

from common.models import Record, VehicleType


class ChecklistItem(Record):
    enrolment = models.ForeignKey("courses.Enrolment", on_delete=models.CASCADE)
    kind = models.CharField(max_length=12)
    done = models.PositiveSmallIntegerField(default=0)
    total = models.PositiveSmallIntegerField()

    class Meta:
        db_table = "checklist_items"
        constraints = [
            models.UniqueConstraint(fields=["enrolment", "kind"], name="one_checklist_kind"),
            models.CheckConstraint(condition=models.Q(done__lte=models.F("total")), name="checklist_bound"),
        ]


class Skill(Record):
    vehicle_type = models.CharField(max_length=7, choices=VehicleType.choices)
    name = models.CharField(max_length=60)
    position = models.PositiveSmallIntegerField()

    class Meta:
        db_table = "skills"
        constraints = [
            models.UniqueConstraint(fields=["vehicle_type", "name"], name="unique_vehicle_skill"),
            models.UniqueConstraint(fields=["vehicle_type", "position"], name="unique_skill_order"),
        ]


class Level(models.TextChoices):
    NEEDS_WORK = "needs_work", "Needs work"
    GETTING_THERE = "getting_there", "Getting there"
    CONFIDENT = "confident", "Confident"


class SkillRating(Record):
    lesson = models.ForeignKey("scheduling.Lesson", on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT)
    rating = models.CharField(max_length=13, choices=Level.choices)

    class Meta:
        db_table = "skill_ratings"
        constraints = [
            models.UniqueConstraint(fields=["lesson", "skill"], name="one_rating_per_lesson_skill"),
            models.CheckConstraint(
                condition=models.Q(rating__in=Level.values), name="valid_skill_level"
            ),
        ]
