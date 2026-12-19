import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction

from accounts.models import Role, User
from common import clock
from common.errors import invalid

signer = signing.Signer(salt="accounts.enrol")


def create_login(person):
    try:
        with transaction.atomic():
            return User.objects.create_user(person.email, None, Role.LEARNER, person=person)
    except IntegrityError:
        if User.objects.filter(email=person.email.lower()).exists():
            raise invalid("This email already has a login.", field="email") from None
        raise


def invite(user):
    token = signer.sign_object([user.pk, user.created_at.timestamp()])
    url = f"{settings.APP_URL}/set-password#{token}"
    try:
        return bool(send_mail("Welcome to FirstGear", f"Set your password within 24 hours:\n{url}",
                              None, [user.email]))
    except Exception:
        logging.getLogger(__name__).exception("Invitation delivery failed for user %s", user.pk)
        return False


@transaction.atomic
def set_password(token, password):
    error = invalid("This link is invalid or has expired.", field="token")
    try:
        pk, created = signer.unsign_object(token)
    except signing.BadSignature:
        raise error from None
    user = User.objects.select_for_update().filter(pk=pk, role=Role.LEARNER, is_active=True).first()
    if (not user or user.has_usable_password() or user.created_at.timestamp() != created
            or not user.created_at <= clock.now() < user.created_at + timedelta(hours=24)):
        raise error
    try:
        validate_password(password, user)
    except ValidationError as exc:
        raise invalid(exc.messages[0], field="password") from exc
    user.set_password(password)
    user.save(update_fields=["password"])
