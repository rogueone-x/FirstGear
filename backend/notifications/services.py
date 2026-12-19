import logging

from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from notifications.models import Message

logger = logging.getLogger(__name__)


def send_email(*, recipient, subject, body):
    """A delivery failure never undoes the action that prompted a message."""
    if not recipient:
        return False
    try:
        return send_mail(subject, body, None, [recipient]) == 1
    except Exception:
        logger.exception("Email delivery failed")
        return False


def send_message(*, person, kind, subject, body, lesson=None, recovery_plan=None):
    """Save a Home banner now and deliver its optional email only after commit."""
    recipient = person.email
    message = Message.objects.create(
        person=person, kind=kind, subject=subject, body=body, lesson=lesson,
        recovery_plan=recovery_plan,
        email_status=Message.EmailStatus.PENDING if recipient else Message.EmailStatus.SKIPPED,
    )
    if recipient:
        transaction.on_commit(lambda: _deliver(message.pk, recipient, subject, body), robust=True)
    return message


def _deliver(message_id, recipient, subject, body):
    delivered = send_email(recipient=recipient, subject=subject, body=body)
    Message.objects.filter(pk=message_id).update(
        email_status=Message.EmailStatus.SENT if delivered else Message.EmailStatus.FAILED,
    )


def unseen_banners(person):
    return person.messages.filter(seen_at=None, reminder_key=None).order_by("-created_at", "-pk")


def lesson_place(start, instructor, vehicle):
    return f"{timezone.localtime(start):%A, %-d %B at %-I:%M %p} with {instructor} in {vehicle}"


def manual_change(lesson, before=None):
    """Office's internal reason must never be included in a learner message."""
    place = lesson_place(lesson.starts_at, lesson.instructor.name, lesson.vehicle.name)
    if before:
        body = f"FirstGear moved your lesson.\nBefore: {before}.\nNow: {place}."
    elif lesson.kind == "test":
        body = f"FirstGear cancelled your car reservation for {place}. Your RTO test is still booked."
    else:
        body = f"FirstGear cancelled your lesson for {place}. No lesson was used."
    return send_message(person=lesson.person, kind="lesson-change", subject="FirstGear: lesson change",
                        body=body, lesson=lesson)


def call_if_unreached(message):
    """Read the outcome of this specific change after its transaction commits."""
    if message is None:
        return None
    message.refresh_from_db(fields=["email_status"])
    if message.email_status in (Message.EmailStatus.FAILED, Message.EmailStatus.SKIPPED):
        return message.person.phone


def remind_once(key, person, subject, body, lesson=None):
    """The unique appointment/date key also protects overlapping worker runs."""
    recipient = person.email or getattr(getattr(person, "user", None), "email", "")
    message, created = Message.objects.get_or_create(reminder_key=key, defaults={
        "person": person, "lesson": lesson, "subject": subject, "body": body, "kind": "day-before",
        "email_status": Message.EmailStatus.PENDING if recipient else Message.EmailStatus.SKIPPED,
    })
    if created and recipient:
        transaction.on_commit(lambda: _deliver(message.pk, recipient, subject, body), robust=True)
    return created
