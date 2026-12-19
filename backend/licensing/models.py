from django.db import models

from common.models import Record


class Licence(Record):
    person = models.ForeignKey("learners.Person", on_delete=models.CASCADE, related_name="licences")
    kind = models.CharField(max_length=8, choices=[("learners", "Learner's"), ("full", "Full")])
    number = models.CharField(max_length=50)
    issued_on = models.DateField()
    expires_on = models.DateField()

    class Meta:
        db_table = "licences"


class RTOTest(Record):
    person = models.ForeignKey(
        "learners.Person", on_delete=models.CASCADE, related_name="rto_tests"
    )
    kind = models.CharField(
        max_length=8, choices=[("learners", "Learner's"), ("driving", "Driving")]
    )
    test_on = models.DateField()
    attempt = models.PositiveSmallIntegerField(default=1)
    result = models.CharField(
        max_length=7,
        choices=[("pending", "Pending"), ("passed", "Passed"), ("failed", "Failed")],
        default="pending",
    )
    lesson = models.OneToOneField(
        "scheduling.Lesson",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rto_test",
    )

    class Meta:
        db_table = "rto_tests"
