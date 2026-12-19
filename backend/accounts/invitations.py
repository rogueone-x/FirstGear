from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from accounts.models import Invitation, Role, User
from common import clock
from common.errors import ApiError, invalid
from notifications.services import send_email

signer = signing.Signer(salt="accounts.enrol")
VALID_FOR = timedelta(hours=24)
MOST_A_DAY = 5


def create_login(person):
    try:
        with transaction.atomic():
            return User.objects.create_user(person.email, None, Role.LEARNER, person=person)
    except IntegrityError:
        if User.objects.filter(email=person.email.lower()).exists():
            raise invalid("This email already has a login.", field="email") from None
        raise


def invite(user):
    """Email a link to set a password, which replaces any earlier one. Returns whether it was sent."""
    return _send(user, Invitation.objects.create(user=user))


def _send(user, invitation):
    token = signer.sign_object([user.pk, user.created_at.timestamp(), invitation.pk])
    url = f"{settings.APP_URL}/set-password#{token}"
    sent = send_email(
        recipient=user.email,
        subject="Welcome to FirstGear",
        body=f"Set your password within 24 hours:\n{url}",
    )
    invitation.email_status = (
        Invitation.EmailStatus.SENT if sent else Invitation.EmailStatus.FAILED
    )
    invitation.save(update_fields=["email_status"])
    return sent


def _learner_login(person_id, *, lock=False):
    users = User.objects.select_for_update() if lock else User.objects
    return get_object_or_404(users, person_id=person_id, role=Role.LEARNER)


def _latest(user):
    return user.invitations.order_by("-pk").first()


def state(person_id):
    """Whether a learner can log in yet, and what became of the last email. Never the link itself."""
    user = _learner_login(person_id)
    latest = _latest(user)
    issued_at = latest.created_at if latest else user.created_at
    activated = user.has_usable_password()
    return {
        "email": user.email,
        "activated": activated,
        # A login made before invitations were recorded has no outcome to show.
        "email_status": latest.email_status if latest else None,
        "issued_at": issued_at,
        "expires_at": issued_at + VALID_FOR,
        "expired": clock.now() >= issued_at + VALID_FOR,
        "can_reissue": not activated and _sent_lately(user) < MOST_A_DAY,
    }


def _sent_lately(user):
    return user.invitations.filter(created_at__gt=clock.now() - timedelta(days=1)).count()


def reissue(person_id):
    """Send a new link to a learner who hasn't set a password. The earlier links stop working."""
    with transaction.atomic():
        user = _learner_login(person_id, lock=True)
        if user.has_usable_password():
            raise ApiError(409, "ALREADY_ACTIVE", "This learner has already set a password.")
        if _sent_lately(user) >= MOST_A_DAY:
            raise ApiError(
                429, "TOO_MANY_INVITATIONS", "Several invitations went out today. Try again tomorrow."
            )
        invitation = Invitation.objects.create(user=user)
    _send(user, invitation)
    return state(person_id)


@transaction.atomic
def set_password(token, password):
    error = invalid("This link is invalid or has expired.", field="token")
    try:
        # A link sent before invitations were recorded doesn't name one.
        pk, created, *named = signer.unsign_object(token)
    except signing.BadSignature:
        raise error from None
    user = User.objects.select_for_update().filter(pk=pk, role=Role.LEARNER, is_active=True).first()
    if not user or user.has_usable_password() or user.created_at.timestamp() != created:
        raise error
    latest = _latest(user)
    issued_at = latest.created_at if latest else user.created_at
    if (named != ([latest.pk] if latest else [])
            or not issued_at <= clock.now() < issued_at + VALID_FOR):
        raise error
    try:
        validate_password(password, user)
    except ValidationError as exc:
        raise invalid(exc.messages[0], field="password") from exc
    user.set_password(password)
    user.save(update_fields=["password"])
