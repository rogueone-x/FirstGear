from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

from common.models import Record


class Role(models.TextChoices):
    LEARNER = "learner"
    INSTRUCTOR = "instructor"
    OFFICE = "office"


class UserManager(BaseUserManager):
    def create_user(self, email, password, role, *, person=None, instructor=None):
        user = self.model(email=email.lower(), role=role, person=person, instructor=instructor)
        user.set_password(password)
        user.save()
        return user

    def get_by_natural_key(self, email):
        return self.get(email=email.lower())


class User(Record, AbstractBaseUser):
    """A login. Who they are lives on the person or instructor it belongs to."""

    last_login = None  # Not needed, and Django would set it from the system time.

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=Role.choices)
    person = models.OneToOneField(
        "learners.Person", on_delete=models.CASCADE, null=True, blank=True, related_name="user"
    )
    instructor = models.OneToOneField(
        "instructors.Instructor",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="user",
    )
    is_active = models.BooleanField(default=True)

    objects = UserManager()

    USERNAME_FIELD = "email"

    class Meta:
        db_table = "users"
        constraints = [
            models.CheckConstraint(name="user_email_lowercase", condition=Q(email=Lower("email"))),
            models.CheckConstraint(
                name="user_role_matches_record",
                condition=(
                    Q(role=Role.LEARNER, person__isnull=False, instructor__isnull=True)
                    | Q(role=Role.INSTRUCTOR, person__isnull=True, instructor__isnull=False)
                    | Q(role=Role.OFFICE, person__isnull=True, instructor__isnull=True)
                ),
            ),
        ]


class Invitation(Record):
    """One email inviting a learner to set a password. Only the newest can be used, and only once."""

    class EmailStatus(models.TextChoices):
        PENDING = "pending"
        SENT = "sent"
        FAILED = "failed"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="invitations")
    email_status = models.CharField(
        max_length=7, choices=EmailStatus.choices, default=EmailStatus.PENDING
    )

    class Meta:
        db_table = "invitations"
