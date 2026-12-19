from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.management.commands.create_demo_logins import EMAILS, PASSWORD
from accounts.models import User
from common.demo.month import SHARE_TOKEN, load_month
from courses.models import Enrolment
from fleet.models import Vehicle
from instructors.models import Instructor
from learners.models import Person
from scheduling.models import Lesson


def has_data():
    """Whether there is anything besides what create_demo_logins adds at startup."""
    return (
        User.objects.exclude(email__in=EMAILS).exists()
        or Person.objects.exclude(user__email__in=EMAILS).exists()
        or Instructor.objects.exclude(user__email__in=EMAILS).exists()
        or Vehicle.objects.exists()
    )


class Command(BaseCommand):
    help = "Fills the database with a month at FirstGear around today, for testing by hand."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset", action="store_true", help="Delete everything already in the database first."
        )

    def handle(self, *, reset, **options):
        if not settings.DEMO_MODE:
            raise CommandError("Seed data has public passwords, so it needs DEMO_MODE=true.")
        if has_data() and not reset:
            raise CommandError("The database has data. Run again with --reset to delete and replace it.")
        load_month()
        self.stdout.write(
            f"Added {Person.objects.count()} people, {Enrolment.objects.count()} enrolments "
            f"and {Lesson.objects.count()} lessons.\n"
            f"Every login has the password {PASSWORD}:\n"
            "  Office      office@example.com\n"
            "  Instructor  instructor@example.com (Suresh), deepa@example.invalid, ...\n"
            "  Learner     learner@example.com (Priya), ishaan@example.invalid, ...\n"
            f"Priya's parent: {settings.APP_URL}/p/{SHARE_TOKEN}"
        )
