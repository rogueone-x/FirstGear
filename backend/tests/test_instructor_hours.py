"""Hours and pay through the authenticated HTTP API against PostgreSQL."""

from datetime import datetime, timedelta

import pytest

from instructors.models import Instructor
from scheduling.models import LessonKind, LessonStatus

from .conftest import IST
from .test_instructor_today import lesson_factory  # noqa: F401

pytestmark = pytest.mark.django_db


def test_completed_teaching_minutes_and_pay_exclude_pickup_and_other_states(
    log_in, suresh, lesson_factory, mailoutbox  # noqa: F811
):
    suresh.instructor.hourly_rate_paise = 10001
    suresh.instructor.save()
    first = lesson_factory(suresh.instructor, offset=0, status=LessonStatus.COMPLETED)
    second = lesson_factory(suresh.instructor, offset=60, status=LessonStatus.COMPLETED)
    second.ends_at += timedelta(minutes=15)
    second.save()
    for offset, status, kind in (
        (150, LessonStatus.NO_SHOW, LessonKind.COURSE),
        (210, LessonStatus.CANCELLED_BY_LEARNER, LessonKind.COURSE),
        (270, LessonStatus.CANCELLED_BY_SCHOOL, LessonKind.COURSE),
        (330, LessonStatus.DRAFTED, LessonKind.COURSE),
        (390, LessonStatus.CONFIRMED, LessonKind.COURSE),
        (450, LessonStatus.COMPLETED, LessonKind.TEST),
    ):
        excluded = lesson_factory(suresh.instructor, offset=offset, status=status, kind=kind)
        if status in (LessonStatus.NO_SHOW, LessonStatus.CANCELLED_BY_LEARNER):
            excluded.uses_lesson = True
            excluded.save()
    response = log_in(suresh).get("/api/instructors/me/hours")
    assert response.status_code == 200
    assert response.json() == {
        "month": "2027-01",
        "instructor": {"id": str(suresh.instructor_id), "name": "Suresh"},
        "hourly_rate_paise": 10001,
        "completed_lessons": 2,
        "minutes": 105,
        "pay_paise": 17502,  # 105 * 10001 / 60, rounded once, not 135 busy minutes
        "lessons": [
            {
                "id": str(lesson.pk),
                "learner": {"id": str(lesson.person_id), "name": lesson.person.name},
                "starts_at": lesson.starts_at.isoformat(),
                "ends_at": lesson.ends_at.isoformat(),
                "minutes": minutes,
            }
            for lesson, minutes in ((first, 45), (second, 60))
        ],
    }
    assert mailoutbox == []


def test_month_boundaries_are_local_and_split_hours(log_in, suresh, lesson_factory, clock):  # noqa: F811
    clock.set(datetime(2027, 1, 31, 23, 30, tzinfo=IST))
    suresh.instructor.hourly_rate_paise = 101
    suresh.instructor.save()
    lesson = lesson_factory(suresh.instructor, status=LessonStatus.COMPLETED)
    client = log_in(suresh)
    january = client.get("/api/instructors/me/hours").json()
    february = client.get("/api/instructors/me/hours", {"month": "2027-02"}).json()
    assert january["month"] == "2027-01"
    assert january["lessons"][0]["id"] == str(lesson.pk)
    assert (january["minutes"], january["pay_paise"]) == (30, 51)
    assert (february["minutes"], february["pay_paise"]) == (15, 25)
    assert client.get("/api/instructors/me/hours", {"month": "2027-03"}).json()["lessons"] == []
    clock.set(datetime(2027, 2, 1, 0, 1, tzinfo=IST))
    assert client.get("/api/instructors/me/hours").json()["month"] == "2027-02"


def test_pay_rounds_monthly_total_only(log_in, suresh, lesson_factory):  # noqa: F811
    suresh.instructor.hourly_rate_paise = 1
    suresh.instructor.save()
    for offset in (0, 60):
        lesson = lesson_factory(suresh.instructor, offset=offset, status=LessonStatus.COMPLETED)
        lesson.ends_at = lesson.starts_at + timedelta(minutes=15)
        lesson.save()
    data = log_in(suresh).get("/api/instructors/me/hours").json()
    assert data["minutes"] == 30
    assert data["pay_paise"] == 1  # each 15-minute lesson alone would round to zero


def test_office_sees_everyone_and_rate_edits_recalculate_past_months(
    api, log_in, office, suresh, priya, lesson_factory, clock, mailoutbox  # noqa: F811
):
    other = Instructor.objects.create(name="Other", hourly_rate_paise=6000)
    lesson_factory(suresh.instructor, status=LessonStatus.COMPLETED)
    lesson_factory(other, status=LessonStatus.COMPLETED)
    own = log_in(suresh)
    office_client = log_in(office)
    path = "/api/instructors/hours"
    assert api.get(path).status_code == 401
    assert log_in(priya).get(path).status_code == 403
    assert own.get(path).status_code == 403
    assert api.get("/api/instructors/me/hours").status_code == 401
    assert log_in(priya).get("/api/instructors/me/hours").status_code == 403
    assert office_client.get("/api/instructors/me/hours").status_code == 403
    assert [entry["instructor"]["name"] for entry in office_client.get(path).json()["instructors"]] == [
        "Other", "Suresh"
    ]
    assert own.get("/api/instructors/me/hours").json()["completed_lessons"] == 1
    assert [row["learner"]["id"] for row in own.get("/api/instructors/me/hours").json()["lessons"]] == [
        str(suresh.instructor.lessons.get().person_id)
    ]
    assert own.put(f"/api/instructors/{other.pk}", {"hourly_rate_paise": 12000}).status_code == 403
    updated = office_client.put(f"/api/instructors/{suresh.instructor_id}", {"hourly_rate_paise": 12001})
    assert updated.status_code == 200
    assert updated.json()["hourly_rate_paise"] == 12001
    clock.set(datetime(2027, 2, 1, 12, tzinfo=IST))
    past = office_client.get(path, {"month": "2027-01"}).json()
    assert past["month"] == "2027-01"
    assert [entry["pay_paise"] for entry in past["instructors"]] == [4500, 9001]
    assert own.get("/api/instructors/me/hours", {"month": "2027-01"}).json()["pay_paise"] == 9001
    assert mailoutbox == []


@pytest.mark.parametrize("month", ["2027-00", "2027-13", "2027-1", "nonsense", "0000-01", "9999-12", ""])
def test_bad_month_returns_field_error(log_in, office, month):
    response = log_in(office).get("/api/instructors/hours", {"month": month})
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID"
    assert response.json()["field"] == "month"
