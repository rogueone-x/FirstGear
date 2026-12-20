from django.db import models

from common.models import Record, VehicleWanted


class Person(Record):
    """An Enquiry until they enrol, then a Learner. Same record throughout."""

    class ReportedLicenceStatus(models.TextChoices):
        UNKNOWN = "unknown", "Unknown"
        NONE = "none", "No licence"
        LEARNERS = "learners", "Learner's licence"
        FULL = "full", "Full driving licence"

    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=13, unique=True)  # +91 and 10 digits
    email = models.EmailField(blank=True)
    source = models.CharField(
        max_length=10,
        choices=[
            ("call", "Call"),
            ("walk_in", "Walk-in"),
            ("whatsapp", "WhatsApp"),
            ("website", "Website"),  # Set by the public form only
        ],
        blank=True,
    )
    wants = models.CharField(max_length=7, choices=VehicleWanted.choices, blank=True)
    self_reported_licence_status = models.CharField(
        max_length=8,
        choices=ReportedLicenceStatus.choices,
        default=ReportedLicenceStatus.UNKNOWN,
    )
    pickup_address = models.TextField(blank=True)
    pickup_area = models.CharField(max_length=100, blank=True)
    woman_instructor_must = models.BooleanField(default=False)

    class Meta:
        db_table = "people"

    def __str__(self):
        return self.name


class ShareLink(Record):
    person = models.ForeignKey(Person, on_delete=models.CASCADE)
    token = models.CharField(max_length=43, unique=True)
    turned_off_at = models.DateTimeField(null=True)

    class Meta:
        db_table = "share_links"
        constraints = [
            models.UniqueConstraint(fields=["person"], condition=models.Q(turned_off_at=None),
                                    name="one_active_progress_link")
        ]


class Availability(Record):
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="availability")
    weekday = models.PositiveSmallIntegerField()
    from_time = models.TimeField()
    to_time = models.TimeField()
    kind = models.CharField(max_length=6, choices=[("prefer", "Prefer"), ("cant", "Can't")])

    class Meta:
        db_table = "availability"
