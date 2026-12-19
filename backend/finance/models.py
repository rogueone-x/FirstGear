from django.conf import settings
from django.db import models

from common import clock
from common.models import Record


class Charge(Record):
    lesson = models.OneToOneField("scheduling.Lesson", null=True, on_delete=models.CASCADE)
    class Kind(models.TextChoices):
        LICENCE_SERVICE = "licence_service", "Licence service"
        GOVERNMENT_FEE = "government_fee", "Government fee"
        EXTRA_LESSON = "extra_lesson", "Extra lesson"

    person = models.ForeignKey("learners.Person", on_delete=models.CASCADE, related_name="charges")
    kind = models.CharField(max_length=16, choices=Kind.choices)
    description = models.CharField(max_length=120)
    amount_paise = models.PositiveIntegerField()

    class Meta:
        db_table = "charges"
        constraints = [models.CheckConstraint(condition=models.Q(amount_paise__gt=0), name="charge_positive")]


class Payment(Record):
    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        CARD = "card", "Card"
        UPI = "upi", "UPI"

    person = models.ForeignKey("learners.Person", on_delete=models.CASCADE, related_name="payments")
    amount_paise = models.PositiveIntegerField()
    method = models.CharField(max_length=4, choices=Method.choices)
    received_at = models.DateTimeField(default=clock.now)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        db_table = "payments"
        constraints = [models.CheckConstraint(condition=models.Q(amount_paise__gt=0), name="payment_positive")]
