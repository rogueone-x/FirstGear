from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q

from accounts.models import Role, User
from instructors.models import Instructor
from learners.models import Person

PASSWORD = "firstgear-demo"
EMAILS = ["learner@example.com", "instructor@example.com", "office@example.com"]


class Command(BaseCommand):
    help = (
        "Adds one login per role in demo mode. Out of it, turns them off: the password is public."
    )

    @transaction.atomic
    def handle(self, **options):
        # seed_data gives its made-up people, all at example.invalid, the same public password.
        User.objects.filter(
            Q(email__in=EMAILS) | Q(email__endswith="@example.invalid")
        ).update(is_active=settings.DEMO_MODE)
        if not settings.DEMO_MODE:
            self.stdout.write("Demo mode is off, so the demo logins are off too.")
            return

        if not User.objects.filter(email="learner@example.com").exists():
            person, _ = Person.objects.get_or_create(
                phone="+910000000001", defaults={"name": "Demo Learner"}
            )
            User.objects.create_user("learner@example.com", PASSWORD, Role.LEARNER, person=person)
        if not User.objects.filter(email="instructor@example.com").exists():
            instructor = Instructor.objects.create(name="Demo Instructor")
            User.objects.create_user(
                "instructor@example.com", PASSWORD, Role.INSTRUCTOR, instructor=instructor
            )
        if not User.objects.filter(email="office@example.com").exists():
            User.objects.create_user("office@example.com", PASSWORD, Role.OFFICE)

        self.stdout.write(f"Log in as learner@, instructor@ or office@example.com: {PASSWORD}")
