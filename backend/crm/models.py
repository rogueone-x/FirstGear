from django.db import models

from common.models import Record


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
