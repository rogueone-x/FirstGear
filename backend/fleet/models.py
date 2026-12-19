from django.db import models

from common.models import Record, VehicleType


class Vehicle(Record):
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=7, choices=VehicleType.choices)
    model = models.CharField(max_length=100)
    registration = models.CharField(max_length=20, unique=True)

    class Meta:
        db_table = "vehicles"


class VehicleDueDate(Record):
    class Kind(models.TextChoices):
        INSURANCE = "insurance"
        RC = "rc"
        PUC = "puc"
        PERMIT = "permit"
        SERVICE = "service"

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="due_dates")
    kind = models.CharField(max_length=9, choices=Kind.choices)
    due_on = models.DateField()

    class Meta:
        db_table = "vehicle_due_dates"


class Breakdown(Record):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="breakdowns")
    reported_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    reported_at = models.DateTimeField()
    note = models.TextField(blank=True)
    returned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "breakdowns"


class VehicleExpense(Record):
    class Kind(models.TextChoices):
        FUEL = "fuel"
        REPAIR = "repair"
        INSURANCE = "insurance"
        SERVICE = "service"

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="expenses")
    kind = models.CharField(max_length=9, choices=Kind.choices)
    amount_paise = models.PositiveBigIntegerField()
    spent_on = models.DateField()

    class Meta:
        db_table = "vehicle_expenses"


class Fine(Record):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name="fines")
    happened_at = models.DateTimeField()
    amount_paise = models.PositiveBigIntegerField()
    reason = models.TextField()
    lesson = models.ForeignKey(
        "scheduling.Lesson", on_delete=models.PROTECT, null=True, blank=True, related_name="fines"
    )
    responsible_note = models.TextField(blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "fines"
