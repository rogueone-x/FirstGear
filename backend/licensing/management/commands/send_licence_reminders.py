import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from licensing.reminders import send_licence_reminders


class Command(BaseCommand):
    help = "Send due licence-date reminders once, or poll every minute with --loop."

    def add_arguments(self, parser):
        parser.add_argument("--loop", action="store_true")

    def handle(self, *args, **options):
        while True:
            sent = send_licence_reminders()
            self.stdout.write(f"Sent {sent} licence reminder(s).")
            if not options["loop"]:
                return
            time.sleep(60)
            close_old_connections()
