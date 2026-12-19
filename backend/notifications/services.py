import logging

from django.core.mail import send_mail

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
