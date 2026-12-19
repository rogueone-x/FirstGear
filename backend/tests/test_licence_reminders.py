from datetime import datetime

from django.core.management import call_command


def test_reminders_send_once_when_wait_opens_and_expiry_approaches(
    office, priya, log_in, clock, mailoutbox
):
    client = log_in(office)
    client.post(
        f"/api/learners/{priya.person_id}/licences",
        {"number": "KL-123", "issued_on": "2026-12-18"},
    )
    call_command("send_licence_reminders")
    assert len(mailoutbox) == 0
    clock.set(datetime.fromisoformat("2027-01-17T00:00:00+05:30"))
    call_command("send_licence_reminders")
    call_command("send_licence_reminders")
    assert len(mailoutbox) == 1
    assert "30-day wait" in mailoutbox[0].body
    assert mailoutbox[0].to == [priya.email]
    clock.set(datetime.fromisoformat("2027-05-19T00:00:00+05:30"))
    call_command("send_licence_reminders")
    call_command("send_licence_reminders")
    assert len(mailoutbox) == 2
    assert "18 June 2027" in mailoutbox[1].body
    assert "expires" in mailoutbox[1].body


def test_late_run_sends_expired_warning_without_obsolete_reminders(office, priya, log_in, mailoutbox):
    log_in(office).post(f"/api/learners/{priya.person_id}/licences", {
        "number": "KL-123", "issued_on": "2026-06-18"
    })
    call_command("send_licence_reminders")
    call_command("send_licence_reminders")
    assert len(mailoutbox) == 1
    assert "has expired" in mailoutbox[0].subject


def test_failed_email_is_visible_and_retried(office, priya, log_in, mailoutbox, settings):
    path = f"/api/learners/{priya.person_id}"
    client = log_in(office)
    client.post(f"{path}/licences", {"number": "KL-123", "issued_on": "2026-08-06"})
    backend = settings.EMAIL_BACKEND
    # Real SMTP backend at a closed local port: a delivery failure, not a mocked service.
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST = "127.0.0.1"
    settings.EMAIL_PORT = 1
    settings.EMAIL_TIMEOUT = 1
    call_command("send_licence_reminders")
    data = client.get(f"{path}/licence").json()
    assert all(reminder["failed"] for reminder in data["reminders"])
    assert all(reminder["sent_at"] is None for reminder in data["reminders"])
    assert data["road_lessons_bookable"] is True
    settings.EMAIL_BACKEND = backend
    call_command("send_licence_reminders")
    call_command("send_licence_reminders")
    assert len(mailoutbox) == 2
    assert all(not reminder["failed"] for reminder in client.get(f"{path}/licence").json()["reminders"])
