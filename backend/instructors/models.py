from django.contrib.postgres.fields import ArrayField
from django.db import models

from common.models import Record, VehicleType


class Instructor(Record):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=13, blank=True)
    is_woman = models.BooleanField(default=False)
    vehicle_types = ArrayField(
        models.CharField(max_length=7, choices=VehicleType.choices), default=list, blank=True
    )
    hourly_rate_paise = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "instructors"

    def __str__(self):
        return self.name


class Shift(Record):
    instructor = models.ForeignKey(Instructor, on_delete=models.CASCADE, related_name="shifts")
    weekday = models.PositiveSmallIntegerField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    break_start = models.TimeField(null=True, blank=True)
    break_end = models.TimeField(null=True, blank=True)

    class Meta:
        db_table = "shifts"


class Leave(Record):
    instructor = models.ForeignKey(Instructor, on_delete=models.CASCADE, related_name="leave")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    reason = models.TextField(blank=True)

    class Meta:
        db_table = "leave"
