from django.db import models

from common.models import Record


class Person(Record):
    """An Enquiry until they enrol, then a Learner. Same record throughout."""

    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=13, unique=True)  # +91 and 10 digits

    class Meta:
        db_table = "people"

    def __str__(self):
        return self.name
