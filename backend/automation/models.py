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

    def affects(self, lesson):
        """Whether the lesson needs the vehicle or the instructor that is missing."""
        if self.breakdown:
            return lesson.vehicle_id == self.breakdown.vehicle_id
        return (
            lesson.instructor_id == self.leave.instructor_id
            and lesson.busy.lower < self.leave.ends_at
            and self.leave.starts_at < lesson.busy.upper
        )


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
    def is_unresolved(self):
        """Whether the plan hasn't moved it, and it hasn't been cancelled, lapsed or taken place."""
        if self.applied_at is not None or self.lesson.status not in UPCOMING:
            return False
        draft = self.lesson.draft
        return draft is None or draft.accepted_at is not None or draft.expires_at > clock.now()

    @property
    def is_open(self):
        """Whether there is still a lesson to fix. Office or the learner may have moved it by hand
        to where it no longer needs what is missing, and then the plan must leave it alone.
        """
        return self.is_unresolved and self.plan.affects(self.lesson)


class ContactOutcome(Record):
    """What came of one call that Office made about a plan, recorded only when Office says so.

    It is about one message that didn't arrive, or one learner who was waiting. A newer message
    starts a new follow-up, which an older call never closes.
    """

    class Outcome(models.TextChoices):
        REACHED = "reached"
        NO_ANSWER = "no_answer"

    plan = models.ForeignKey(RecoveryPlan, on_delete=models.CASCADE, related_name="contacts")
    message = models.ForeignKey(
        "notifications.Message",
        on_delete=models.CASCADE,
        related_name="contacts",
        null=True,
        blank=True,
    )
    waiting_item = models.ForeignKey(
        RecoveryItem, on_delete=models.CASCADE, related_name="contacts", null=True, blank=True
    )
    outcome = models.CharField(max_length=9, choices=Outcome.choices)
    contacted_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")

    class Meta:
        db_table = "contact_outcomes"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(message__isnull=False, waiting_item=None)
                | models.Q(message=None, waiting_item__isnull=False),
                name="contact_outcome_one_subject",
            )
        ]
