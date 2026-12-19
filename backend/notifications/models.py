from django.db import models

from common.models import Record


class Message(Record):
    class EmailStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"
        SKIPPED = "skipped", "Skipped"

    person = models.ForeignKey("learners.Person", on_delete=models.CASCADE, related_name="messages")
    lesson = models.ForeignKey("scheduling.Lesson", on_delete=models.SET_NULL, null=True, blank=True)
    recovery_plan = models.ForeignKey(
        "automation.RecoveryPlan", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="messages",
    )
    kind = models.CharField(max_length=40)
    subject = models.CharField(max_length=120)
    body = models.TextField()
    email_status = models.CharField(max_length=7, choices=EmailStatus.choices)
    seen_at = models.DateTimeField(null=True, blank=True)
    reminder_key = models.CharField(max_length=64, unique=True, null=True)

    class Meta:
        db_table = "messages"
