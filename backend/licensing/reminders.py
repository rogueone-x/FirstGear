from datetime import timedelta

from django.conf import settings
from django.db import transaction

from common import clock
from learners.models import Person
from licensing.models import LicenceReminder
from licensing.services import current_licence, is_refresher, today
from notifications.services import send_email


def send_licence_reminders():
    sent = 0
    person_ids = (
        Person.objects.filter(licences__kind="learners").values_list("pk", flat=True).distinct()
    )
    for person_id in person_ids:
        # Same lock as Office corrections, also serialises overlapping scheduler runs.
        with transaction.atomic():
            person = Person.objects.select_for_update().get(pk=person_id)
            refresher = is_refresher(person)
            licence = current_licence(person, refresher=refresher)
            if refresher or not licence:
                continue
            day = today()
            opens = licence.issued_on + timedelta(days=30)
            expires = licence.expires_on
            warning_on = expires - timedelta(days=settings.LICENCE_EXPIRY_WARNING_DAYS)
            events = []
            if opens <= day <= expires:
                events.append(
                    (
                        "eligible", opens, "Your 30-day wait is complete",
                        "Your 30-day wait is complete. Contact Office about your driving test.",
                    )
                )
            if warning_on <= day <= expires:
                events.append(
                    (
                        "expiry", warning_on, "Your learner's licence expires soon",
                        (
                            f"Your learner's licence expires on {expires:%d %B %Y}. "
                            "Contact Office to plan your driving test."
                        ),
                    )
                )
            if day > expires:
                events.append(
                    (
                        "expired", expires + timedelta(days=1), "Your learner's licence has expired",
                        (
                            f"Your learner's licence expired on {expires:%d %B %Y}. "
                            "Road lessons and driving tests need a valid licence. Contact Office."
                        ),
                    )
                )
            for kind, due_on, subject, body in events:
                reminder, _ = LicenceReminder.objects.get_or_create(
                    licence=licence, kind=kind, due_on=due_on
                )
                if reminder.sent_at:
                    continue
                recipient = person.email or getattr(getattr(person, "user", None), "email", "")
                delivered = send_email(
                    recipient=recipient,
                    subject=subject,
                    body=f"{person.name},\n\n{body}\n\n{settings.APP_URL}/learner/licence",
                )
                reminder.failed = not delivered
                if delivered:
                    reminder.sent_at = clock.now()
                    sent += 1
                reminder.save(update_fields=["failed", "sent_at"])
    return sent
