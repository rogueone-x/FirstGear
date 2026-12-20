from django.db import models

from common.models import Record, VehicleWanted
from learners.models import Person


class FollowUp(Record):
    person = models.ForeignKey(
        "learners.Person", on_delete=models.CASCADE, related_name="follow_ups"
    )
    note = models.TextField()
    by_user = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, related_name="follow_ups"
    )

    class Meta:
        db_table = "follow_ups"


class RepeatEnquiry(Record):
    """What someone already on record sent from the public form. Their record stays as it was."""

    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="repeat_enquiries")
    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True)
    wants = models.CharField(max_length=7, choices=VehicleWanted.choices)
    self_reported_licence_status = models.CharField(
        max_length=8, choices=Person.ReportedLicenceStatus.choices
    )
    handled_at = models.DateTimeField(null=True)
    handled_by = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, null=True, related_name="+"
    )
    note = models.TextField(blank=True)

    class Meta:
        db_table = "repeat_enquiries"
        constraints = [
            models.UniqueConstraint(
                fields=["person"],
                condition=models.Q(handled_at=None),
                name="one_open_repeat_enquiry",
            )
        ]
