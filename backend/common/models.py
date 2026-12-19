from django.db import models

from common import clock


class VehicleType(models.TextChoices):
    CAR = "car", "Car"
    SCOOTER = "scooter", "Scooter"


class Record(models.Model):
    """Base for every table. Don't use auto_now or auto_now_add: they skip the clock."""

    created_at = models.DateTimeField(default=clock.now, editable=False)

    class Meta:
        abstract = True
