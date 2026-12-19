from datetime import timedelta

from django.utils import timezone

from common import clock
from config.school import DAY_BEFORE_HOUR
from licensing.models import RTOTest
from notifications.services import remind_once
from scheduling.models import Lesson, LessonKind, LessonStatus


def send_day_before_reminders():
    now = timezone.localtime(clock.now())
    if now.hour < DAY_BEFORE_HOUR:
        return 0
    tomorrow = now.date() + timedelta(days=1)
    scheduled = Lesson.objects.filter(
        starts_at__date=tomorrow, status=LessonStatus.CONFIRMED,
    ).select_related("person", "vehicle", "instructor", "rto_test").order_by("pk")
    count = 0
    for lesson in scheduled:
        test = getattr(lesson, "rto_test", None)
        if test and test.result != "pending":
            continue
        event = "Driving test" if lesson.kind == LessonKind.TEST else "Lesson"
        key = f"test:{test.pk}" if test else f"lesson:{lesson.pk}"
        pickup = (lesson.person.pickup_address or "Ask Office") if lesson.has_pickup else "No home pick-up"
        body = (
            f"{event} tomorrow, {timezone.localtime(lesson.starts_at):%-d %B at %-I:%M %p} IST.\n"
            f"Instructor: {lesson.instructor.name}\nVehicle: {lesson.vehicle.name}\nPick-up: {pickup}"
        )
        count += remind_once(f"{key}:{tomorrow}", lesson.person, f"{event} tomorrow", body, lesson)

    # Online tests and older driving appointments may have just a date.
    tests = RTOTest.objects.filter(test_on=tomorrow, result="pending", lesson=None).select_related("person")
    for test in tests:
        event = "Driving test" if test.kind == "driving" else "Online learner's licence test"
        body = f"{event} tomorrow, {tomorrow:%-d %B}. Contact Office for the time and arrangements."
        count += remind_once(f"test:{test.pk}:{tomorrow}", test.person, f"{event} tomorrow", body)
    return count
