from django.db import models

from common.models import Record, VehicleType


class Person(Record):
    """An Enquiry until they enrol, then a Learner. Same record throughout."""

    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=13, unique=True)  # +91 and 10 digits
    email = models.EmailField(blank=True)
    source = models.CharField(
        max_length=10,
        choices=[("call", "Call"), ("walk_in", "Walk-in"), ("whatsapp", "WhatsApp")],
        blank=True,
    )
    wants = models.CharField(max_length=7, choices=VehicleType.choices, blank=True)
    pickup_address = models.TextField(blank=True)
    pickup_area = models.CharField(max_length=100, blank=True)
    woman_instructor_must = models.BooleanField(default=False)

    class Meta:
        db_table = "people"

    def __str__(self):
        return self.name


class Availability(Record):
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="availability")
    weekday = models.PositiveSmallIntegerField()
    from_time = models.TimeField()
    to_time = models.TimeField()
    kind = models.CharField(max_length=6, choices=[("prefer", "Prefer"), ("cant", "Can't")])

    class Meta:
        db_table = "availability"
