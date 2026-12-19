from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.db import models

from common.models import Record
from config.school import PICKUP_BUFFER


class LessonKind(models.TextChoices):
    TRIAL = "trial"
    COURSE = "course"
    EXTRA = "extra"
    TEST = "test"


class LessonStatus(models.TextChoices):
    DRAFTED = "drafted"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    NO_SHOW = "no_show"
    CANCELLED_BY_LEARNER = "cancelled_by_learner"
    CANCELLED_BY_SCHOOL = "cancelled_by_school"


# A lesson with any other status has given its slot back.
HOLDS_SLOT = [
    LessonStatus.DRAFTED,
    LessonStatus.CONFIRMED,
    LessonStatus.COMPLETED,
    LessonStatus.NO_SHOW,
]


# A lesson that may still take place, so it can be moved.
UPCOMING = [LessonStatus.DRAFTED, LessonStatus.CONFIRMED]


class CourseDraft(Record):
    enrolment = models.ForeignKey("courses.Enrolment", on_delete=models.CASCADE, related_name="drafts")
    expires_at = models.DateTimeField(db_index=True)
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "course_drafts"


class LessonQuerySet(models.QuerySet):
    def expired_drafts(self, now):
        return self.filter(status=LessonStatus.DRAFTED, draft__expires_at__lte=now)

    def without_expired_drafts(self, now):
        return self.exclude(status=LessonStatus.DRAFTED, draft__expires_at__lte=now)


class Lesson(Record):
    objects = LessonQuerySet.as_manager()

    person = models.ForeignKey("learners.Person", on_delete=models.PROTECT, related_name="lessons")
    enrolment = models.ForeignKey(
        "courses.Enrolment", on_delete=models.PROTECT, related_name="lessons", null=True, blank=True
    )
    draft = models.ForeignKey(
        CourseDraft, on_delete=models.SET_NULL, related_name="lessons", null=True, blank=True
    )
    instructor = models.ForeignKey(
        "instructors.Instructor", on_delete=models.PROTECT, related_name="lessons"
    )
    vehicle = models.ForeignKey("fleet.Vehicle", on_delete=models.PROTECT, related_name="lessons")
    kind = models.CharField(max_length=6, choices=LessonKind.choices)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    has_pickup = models.BooleanField(default=False)
    busy = models.GeneratedField(
        expression=models.Func(
            models.Case(
                models.When(
                    has_pickup=True,
                    # UTC timestamp arithmetic is immutable in PostgreSQL. Subtracting an
                    # interval directly from timestamptz can depend on the session time zone.
                    then=models.Func(
                        models.Value("UTC"),
                        models.Func(models.Value("UTC"), "starts_at", function="TIMEZONE")
                        - models.Value(PICKUP_BUFFER),
                        function="TIMEZONE",
                        output_field=models.DateTimeField(),
                    ),
                ),
                default=models.F("starts_at"),
                output_field=models.DateTimeField(),
            ),
            "ends_at",
            function="TSTZRANGE",
        ),
        output_field=DateTimeRangeField(),
        db_persist=True,
    )
    status = models.CharField(max_length=20, choices=LessonStatus.choices)
    uses_lesson = models.BooleanField(default=False)
    changed_by_school = models.BooleanField(default=False)
    note = models.TextField(blank=True)

    class Meta:
        db_table = "lessons"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(starts_at__lt=models.F("ends_at")),
                name="lesson_positive_duration",
            ),
            *[
                ExclusionConstraint(
                    name=f"no_{resource}_overlap",
                    expressions=[
                        (resource, RangeOperators.EQUAL),
                        ("busy", RangeOperators.OVERLAPS),
                    ],
                    condition=models.Q(status__in=HOLDS_SLOT),
                    deferrable=models.Deferrable.DEFERRED,
                )
                for resource in ("instructor", "vehicle", "person")
            ],
        ]


class UnplacedLesson(Record):
    """A course lesson that drafting found no slot for, until Office places it by hand.

    It has no lesson of its own yet: placing it creates one. Its item stays on Office Today for as
    long as it waits, which `scheduling.unplaced.outstanding` works out.
    """

    draft = models.ForeignKey(CourseDraft, on_delete=models.CASCADE, related_name="unplaced")
    # The days drafting searched. Office's options come from the same days, from today on.
    first_day = models.DateField()
    last_day = models.DateField()
    ideal_day = models.DateField(help_text="Where even spacing would have put it.")
    placed_at = models.DateTimeField(null=True, blank=True)
    placed_by = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    lesson = models.OneToOneField(
        Lesson, on_delete=models.SET_NULL, related_name="placed_from", null=True, blank=True
    )
    reason = models.TextField(blank=True)
    overridden = models.JSONField(
        default=list, help_text="The Needs that Office broke, once agreed with the learner."
    )

    class Meta:
        db_table = "unplaced_lessons"


class LessonChange(Record):
    """One change the school made to a lesson: what it was, what it became, who did it and why.

    A cancelled lesson became nothing, so its new place is empty.
    """

    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="changes")
    old_instructor = models.ForeignKey(
        "instructors.Instructor", on_delete=models.PROTECT, related_name="+"
    )
    new_instructor = models.ForeignKey(
        "instructors.Instructor", on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    old_vehicle = models.ForeignKey("fleet.Vehicle", on_delete=models.PROTECT, related_name="+")
    new_vehicle = models.ForeignKey(
        "fleet.Vehicle", on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    old_starts_at = models.DateTimeField()
    new_starts_at = models.DateTimeField(null=True, blank=True)
    changed_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")
    reason = models.TextField()

    class Meta:
        db_table = "lesson_changes"
