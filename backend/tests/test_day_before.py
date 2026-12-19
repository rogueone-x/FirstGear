from datetime import timedelta

from django.core.management import call_command

from licensing.models import RTOTest
from notifications.models import Message

from .conftest import TUESDAY
from .test_monday_snapshot import demo_mode, mode  # noqa: F401
from .test_slots import add_instructor, add_lesson, add_vehicle, at, enrol


def test_evening_job(priya, office, log_in, clock, mailoutbox, django_capture_on_commit_callbacks):
    teacher, car = add_instructor(), add_vehicle()
    person = priya.person
    enrol(person)
    person.pickup_address = "West gate"
    person.save()
    add_lesson(person, teacher, car, at("09:00"), has_pickup=True)
    reserved = add_lesson(person, teacher, car, at("10:00"), kind="test")
    RTOTest.objects.create(person=person, kind="driving", test_on=TUESDAY, lesson=reserved)
    for hour, status in enumerate(["drafted", "cancelled_by_school", "cancelled_by_learner", "no_show"], 11):
        add_lesson(person, teacher, car, at(f"{hour}:00"), status=status)
    add_lesson(person, teacher, car, at("09:00") + timedelta(days=1))
    client = log_in(office)
    response = client.post(f"/api/learners/{person.pk}/tests", {"kind": "learners", "test_on": TUESDAY})
    assert response.status_code == 201
    clock.set(clock.now().replace(hour=17, minute=59))
    call_command("send_day_before_reminders")
    assert not Message.objects.exists()
    clock.advance(minutes=1)
    with django_capture_on_commit_callbacks(execute=True):
        call_command("send_day_before_reminders")
        clock.advance(hours=2)
        call_command("send_day_before_reminders")
    assert len(mailoutbox) == 3
    lesson, driving, online = mailoutbox
    for email in (lesson, driving):
        assert teacher.name in email.body and car.name in email.body
        assert email.to == [priya.email]
    assert "9:00 AM" in lesson.body and "West gate" in lesson.body
    assert "10:00 AM" in driving.body and "No home pick-up" in driving.body
    assert "Online" in online.body and "12 January" in online.body and "Office" in online.body
    assert log_in(priya).get("/api/learners/me/home").json()["banners"] == []


def test_demo_clock_failure_does_not_stop_others(
    demo_mode,  # noqa: F811
    office, priya, rohan, log_in, monkeypatch, mailoutbox, django_capture_on_commit_callbacks,
):
    from django.core.mail import send_mail

    def send(subject, body, sender, recipients):
        if recipients == [priya.email]:
            raise OSError("Delivery failed")
        return send_mail(subject, body, sender, recipients)

    monkeypatch.setattr("notifications.services.send_mail", send)
    car, teacher = add_vehicle(), add_instructor()
    add_lesson(priya.person, teacher, car, at("09:00"))
    add_lesson(rohan.person, teacher, car, at("10:00"))
    client = log_in(office)
    with django_capture_on_commit_callbacks(execute=True):
        for _ in range(2):
            assert client.post("/api/demo/clock", {"now": "2027-01-11T12:30:00Z"}).status_code == 200
    assert Message.objects.get(person=priya.person).email_status == "failed"
    assert Message.objects.get(person=rohan.person).email_status == "sent"
    assert [m.to for m in mailoutbox] == [[rohan.email]]
