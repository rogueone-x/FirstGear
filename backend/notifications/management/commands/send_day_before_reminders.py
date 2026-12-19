import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from notifications.reminders import send_day_before_reminders


class Command(BaseCommand):
    help = "Check tomorrow's lessons and tests after 6 PM IST, once or every minute."

    def add_arguments(self, parser):
        parser.add_argument("--loop", action="store_true")

    def handle(self, *args, **options):
        while True:
            count = send_day_before_reminders()
            self.stdout.write(f"Recorded {count} new day-before reminder(s).")
            if not options["loop"]:
                return
            time.sleep(60)
            close_old_connections()
