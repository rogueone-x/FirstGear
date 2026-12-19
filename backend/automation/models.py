from django.db import models

from common import clock
from common.models import Record
from scheduling.models import UPCOMING


class RecoveryPlan(Record):
    class Cause(models.TextChoices):
        BREAKDOWN = "breakdown"
        ABSENCE = "absence"

    cause = models.CharField(max_length=9, choices=Cause.choices)
    # One to one, so that a breakdown or an absence can never have two plans.
    breakdown = models.OneToOneField(
        "fleet.Breakdown",
        on_delete=models.CASCADE,
        related_name="recovery_plan",
        null=True,
        blank=True,
    )
    leave = models.OneToOneField(
        "instructors.Leave",
        on_delete=models.CASCADE,
        related_name="recovery_plan",
        null=True,
        blank=True,
    )
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "recovery_plans"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cause="breakdown", breakdown__isnull=False, leave=None)
                | models.Q(cause="absence", breakdown=None, leave__isnull=False),
                name="recovery_plan_one_cause",
            )
        ]


class RecoveryItem(Record):
    plan = models.ForeignKey(RecoveryPlan, on_delete=models.CASCADE, related_name="items")
    # A drafted lesson is deleted when it lapses, and then there is nothing left to fix.
    lesson = models.ForeignKey(
        "scheduling.Lesson", on_delete=models.CASCADE, related_name="recovery_items"
    )
    options = models.JSONField(help_text="As in the API, best first.")
    chosen = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Index into options. Empty when Office must decide."
    )
    decision_reason = models.TextField(blank=True)
    applied_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "recovery_items"
        constraints = [
            models.UniqueConstraint(fields=["plan", "lesson"], name="recovery_item_once")
        ]

    @property
    def is_open(self):
        """Whether there is still a lesson to fix: not once it moved, was cancelled or took place."""
        if self.applied_at is not None or self.lesson.status not in UPCOMING:
            return False
        draft = self.lesson.draft
        return draft is None or draft.accepted_at is not None or draft.expires_at > clock.now()
