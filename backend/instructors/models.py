from django.db import models

from common.models import Record


class Instructor(Record):
    name = models.CharField(max_length=100)

    class Meta:
        db_table = "instructors"

    def __str__(self):
        return self.name
