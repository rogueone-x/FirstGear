from datetime import datetime, timedelta

import pytest
from django.core.management import CommandError, call_command
from django.db import connection
from rest_framework.test import APIClient

from common.demo.month import SHARE_TOKEN
from courses.models import Enrolment
from fleet.models import Fine, Vehicle
from instructors.models import Instructor
from learners.models import Person
from learning.practice import theory_ready
from scheduling.models import Lesson, LessonStatus

from .conftest import IST

PASSWORD = "firstgear-demo"


@pytest.fixture
def seed(db, settings, tmp_path):
    settings.DEMO_MODE = True
    settings.MEDIA_ROOT = tmp_path

    def _seed(**options):
        call_command("seed_data", **options)
        # The overlap constraints are deferred, so check them as a commit would.
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
            cursor.execute("SET CONSTRAINTS ALL DEFERRED")

    return _seed


def log_in(email):
    client = APIClient()
    response = client.post("/api/login", {"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['token']}")
    return client


def get(client, path):
    response = client.get(path)
    assert response.status_code == 200, (path, response.content)
    return response.json()


@pytest.mark.parametrize("now", [
    datetime(2026, 12, 20, 2, 30, tzinfo=IST),
    datetime(2027, 1, 1, 0, 1, tzinfo=IST),
    datetime(2027, 3, 1, 7, 0, tzinfo=IST),
    datetime(2028, 2, 29, 13, 0, tzinfo=IST),
    datetime(2026, 8, 31, 23, 59, tzinfo=IST),
])
def test_seeds_at_any_time(seed, clock, now):
    clock.set(now)
    seed()
    assert not Lesson.objects.filter(status=LessonStatus.COMPLETED, ends_at__gt=now).exists()
    for model in (Person, Enrolment, Lesson):
        assert not model.objects.filter(created_at__gt=now).exists()


def test_scenes_from_the_problem_statement(seed, clock):
    seed()
    office = log_in("office@example.com")

    # The rush, and what needs Office's attention
    start = datetime.combine(clock.now().astimezone(IST).date(), datetime.min.time(), IST)
    rush = Lesson.objects.filter(starts_at__gte=start, starts_at__lt=start + timedelta(hours=9))
    assert rush.count() == 15
    attention = get(office, "/api/attention")
    titles = " | ".join(item["title"] for item in attention)
    for expected in (
        "Sneha's enquiry", "Vikram has", "Suresh has", "Scooter 4's INSURANCE is running out",
        "Car 5's SERVICE is running out", "Car 12's PUC is overdue", "Harsh has",
        "Kiran's learner's licence is running out", "Lata's learner's licence has expired",
        "Varun needs a new driving test date", "Nikhil can book a driving test",
    ):
        assert expected in titles

    for item in attention:
        if item["kind"] != "breakdown-later":
            continue
        context = item["context"]
        vehicle = get(office, f"/api/vehicles/{context['subject_id']}")
        assert vehicle["out_of_service"], item["title"]
        assert any(
            "out_of_service" in lesson["reasons"]
            and datetime.fromisoformat(lesson["starts_at"]).astimezone(IST).date().isoformat()
            == context["date"]
            for lesson in vehicle["affected_lessons"]
        ), item["title"]

    # Lesson 12 of 20, with the weak skills visible to the instructor and the parent
    priya = Enrolment.objects.get(person__name="Priya")
    assert priya.next_lesson_number in (12, 13)
    shared = get(APIClient(), f"/api/shared/{SHARE_TOKEN}")
    levels = {row["name"]: row["rating"] for row in shared["skills"]}
    assert levels["Steering"] == "confident"
    assert levels["Hill start"] == levels["Reverse parking"] == "needs_work"

    # Next week's online test
    waiting = Person.objects.filter(rto_tests__kind="learners", rto_tests__result="pending")
    assert waiting.count() == 10
    assert sum(theory_ready(person.pk) for person in waiting) == 4

    # Nobody's lessons go over their course, and Ishaan has a whole course to accept
    assert all(row.lessons_left >= 0 for row in Enrolment.objects.all())
    home = get(log_in("ishaan@example.invalid"), "/api/learners/me/home")
    assert home["drafted_lessons"] > 0

    assert Fine.objects.filter(confirmed_at=None).count() == 2
    month = get(office, "/api/business?period=month")
    assert month["dues"] and month["has_data"]
    get(office, "/api/learners")
    get(office, "/api/vehicles")
    get(log_in("instructor@example.com"), "/api/instructors/me/today")


def test_keeps_existing_data_unless_told_to_reset(seed):
    Instructor.objects.create(name="Real Instructor")
    with pytest.raises(CommandError, match="--reset"):
        seed()
    assert Instructor.objects.get().name == "Real Instructor"
    seed(reset=True)
    assert Vehicle.objects.count() == 18
    assert not Instructor.objects.filter(name="Real Instructor").exists()


def test_needs_demo_mode_and_its_logins_stop_with_it(seed, settings, api):
    seed()
    settings.DEMO_MODE = False
    with pytest.raises(CommandError, match="DEMO_MODE"):
        call_command("seed_data", reset=True)
    call_command("create_demo_logins")
    for email in ("office@example.com", "ishaan@example.invalid", "deepa@example.invalid"):
        assert api.post("/api/login", {"email": email, "password": PASSWORD}).status_code == 401
