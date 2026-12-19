import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from common import clock
from scheduling.lessons import release_expired_drafts


class Command(BaseCommand):
    help = "Release expired draft reservations once, or run hourly with --loop."

    def add_arguments(self, parser):
        parser.add_argument("--loop", action="store_true")

    def handle(self, *args, **options):
        while True:
            deleted = release_expired_drafts(clock.now())
            self.stdout.write(f"Released {deleted} expired draft lesson(s).")
            if not options["loop"]:
                return
            time.sleep(3600)
            close_old_connections()
