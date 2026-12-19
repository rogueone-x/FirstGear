from django.db import models

from common.models import Record, VehicleType


class Course(Record):
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    price_paise = models.PositiveIntegerField()
    included_lessons = models.PositiveSmallIntegerField(null=True, blank=True)
    lesson_minutes = models.PositiveSmallIntegerField()
    vehicle_type = models.CharField(max_length=7, choices=VehicleType.choices)
    has_rto_help = models.BooleanField(default=False)

    @property
    def is_refresher(self):
        """For people who already hold a full licence."""
        return self.code == "refresher"

    class Meta:
        db_table = "courses"


class Enrolment(Record):
    person = models.ForeignKey(
        "learners.Person", on_delete=models.CASCADE, related_name="enrolments"
    )
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="enrolments")
    price_paise = models.PositiveIntegerField()
    included_lessons = models.PositiveSmallIntegerField()
    signature_file = models.FileField(upload_to="signatures/", blank=True)
    signed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    @property
    def lessons_left(self):
        return self.included_lessons - self.lessons.filter(kind="course", uses_lesson=True).count()

    @property
    def next_lesson_number(self):
        remaining = self.lessons_left
        if remaining <= 0:
            return None
        return self.included_lessons - remaining + 1

    class Meta:
        db_table = "enrolments"
