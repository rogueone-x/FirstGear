"""Checks the fake clock and captured mailer themselves.

A deliberate exception to testing through the API: no endpoint shows a time or sends email yet.
"""

from django.conf import settings
from django.core.mail import send_mail

from learners.models import Person


def test_records_are_stamped_by_the_clock(clock, db):
    first = Person.objects.create(name="Neha", phone="+919800000041")
    clock.advance(hours=3)
    second = Person.objects.create(name="Arjun", phone="+919800000042")

    assert first.created_at.isoformat() == "2027-01-11T06:15:00+05:30"
    assert second.created_at.isoformat() == "2027-01-11T09:15:00+05:30"


def test_email_is_captured_not_sent(mailoutbox):
    send_mail("Your lesson moved", "It is now in Car 3.", None, ["priya@example.com"])

    assert [(m.to, m.from_email) for m in mailoutbox] == [
        (["priya@example.com"], settings.DEFAULT_FROM_EMAIL)
    ]
