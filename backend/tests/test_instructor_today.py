from datetime import datetime, time, timedelta

import pytest

from courses.models import Course, Enrolment
from fleet.models import Vehicle
from instructors.models import Instructor, Leave, Shift
from learners.models import Person
from scheduling.models import Lesson, LessonKind, LessonStatus

from .conftest import IST

pytestmark = pytest.mark.django_db


@pytest.fixture
def lesson_factory(clock):
    def make(instructor, *, offset=0, kind=LessonKind.COURSE, status=LessonStatus.CONFIRMED):
        number = Person.objects.count() + 1
        person = Person.objects.create(
            name=f"Learner {number}",
            phone=f"+910000000{number:03}",
            pickup_address=f"{number} Demo Street",
        )
        course, _ = Course.objects.get_or_create(
            code="car",
            defaults={
                "name": "Car",
                "price_paise": 750000,
                "included_lessons": 20,
                "lesson_minutes": 45,
                "vehicle_type": "car",
            },
        )
        enrolment = Enrolment.objects.create(
            person=person, course=course, price_paise=750000, included_lessons=20
        )
        vehicle = Vehicle.objects.create(
            name=f"Car {number}", type="car", model="Demo", registration=f"DEMO {number}"
        )
        start = clock.now() + timedelta(minutes=offset)
        return Lesson.objects.create(
            person=person,
            instructor=instructor,
            vehicle=vehicle,
            enrolment=enrolment,
            kind=kind,
            starts_at=start,
            ends_at=start + timedelta(minutes=45),
            has_pickup=True,
            status=status,
        )

    return make


def test_today_lists_only_own_lessons_in_time_order(log_in, suresh, lesson_factory, clock):
    first = lesson_factory(suresh.instructor, offset=0)
    second = lesson_factory(suresh.instructor, offset=60)
    lesson_factory(Instructor.objects.create(name="Other"), offset=0)
    lesson_factory(suresh.instructor, offset=120, status=LessonStatus.CANCELLED_BY_SCHOOL)
    lesson_factory(suresh.instructor, offset=24 * 60)
    response = log_in(suresh).get("/api/instructors/me/today")
    assert response.status_code == 200
    data = response.json()
    assert data["date"] == "2027-01-11"
    assert [item["id"] for item in data["lessons"]] == [str(first.id), str(second.id)]
    assert data["lessons"][0]["learner"]["name"] == first.person.name
    assert data["lessons"][0]["vehicle"]["name"] == first.vehicle.name
    assert data["lessons"][0]["pickup_address"] == first.person.pickup_address
    assert data["lessons"][0]["phone"] == first.person.phone
    assert datetime.fromisoformat(data["lessons"][0]["starts_at"]) == clock.now()


def test_instructor_today_is_instructor_only(api, log_in, office, priya):
    assert api.get("/api/instructors/me/today").status_code == 401
    for user in (office, priya):
        assert log_in(user).get("/api/instructors/me/today").status_code == 403


@pytest.mark.parametrize(("action", "status"), [("complete", "completed"), ("no-show", "no_show")])
def test_mark_started_lesson_uses_one(log_in, suresh, lesson_factory, action, status, mailoutbox):
    lesson = lesson_factory(suresh.instructor)
    client = log_in(suresh)
    response = client.post(f"/api/lessons/{lesson.pk}/{action}", {})
    assert response.status_code == 200
    assert response.json() == {"id": str(lesson.pk), "status": status, "uses_lesson": True}
    lesson.refresh_from_db()
    assert lesson.enrolment.lessons_left == 19
    assert client.post(f"/api/lessons/{lesson.pk}/{action}", {}).status_code == 422
    assert mailoutbox == []


@pytest.mark.parametrize("action", ["complete", "no-show"])
def test_other_instructor_and_early_transition_refused(
    log_in, suresh, lesson_factory, action, clock
):
    own = lesson_factory(suresh.instructor, offset=60)
    other = lesson_factory(Instructor.objects.create(name="Other"), offset=0)
    client = log_in(suresh)
    assert client.post(f"/api/lessons/{other.pk}/{action}", {}).status_code == 403
    assert client.post(f"/api/lessons/{own.pk}/{action}", {}).status_code == 422
    own.refresh_from_db()
    assert own.status == LessonStatus.CONFIRMED and not own.uses_lesson
    clock.advance(minutes=60)
    assert client.post(f"/api/lessons/{own.pk}/{action}", {}).status_code == 200


def test_driving_test_does_not_use_course_lesson(log_in, suresh, lesson_factory):
    lesson = lesson_factory(suresh.instructor, kind=LessonKind.TEST)
    response = log_in(suresh).post(f"/api/lessons/{lesson.pk}/complete", {"note": "Done"})
    assert response.status_code == 200 and not response.json()["uses_lesson"]
    lesson.refresh_from_db()
    assert lesson.note == "Done"
    assert lesson.enrolment.lessons_left == 20


def test_ratings_are_not_silently_discarded(log_in, suresh, lesson_factory):
    lesson = lesson_factory(suresh.instructor)
    response = log_in(suresh).post(
        f"/api/lessons/{lesson.pk}/complete",
        {"ratings": [{"skill_id": "7", "rating": "needs_work"}]},
    )
    assert response.status_code == 422
    assert response.json()["field"] == "ratings"
    lesson.refresh_from_db()
    assert lesson.status == LessonStatus.CONFIRMED


def test_next_working_day_skips_full_leave_and_accepts_partial_leave(log_in, suresh):
    instructor = suresh.instructor
    for weekday in (1, 2, 3):
        Shift.objects.create(
            instructor=instructor, weekday=weekday, start_time=time(6), end_time=time(14)
        )
    Leave.objects.create(
        instructor=instructor,
        starts_at=datetime(2027, 1, 12, 5, tzinfo=IST),
        ends_at=datetime(2027, 1, 13, 8, tzinfo=IST),
    )
    response = log_in(suresh).get("/api/instructors/me/today")
    assert response.json()["lessons"] == []
    assert response.json()["next_working_day"] == "2027-01-13"


def test_next_working_day_with_no_shift_is_null(log_in, suresh):
    assert log_in(suresh).get("/api/instructors/me/today").json()["next_working_day"] is None


def test_office_leave_update_changes_instructor_next_working_day(log_in, office, suresh):
    instructor = suresh.instructor
    for weekday in (1, 2):
        Shift.objects.create(
            instructor=instructor, weekday=weekday, start_time=time(6), end_time=time(14)
        )
    instructor_api = log_in(suresh)
    assert instructor_api.get("/api/instructors/me/today").json()["next_working_day"] == "2027-01-12"
    response = log_in(office).post(
        f"/api/instructors/{instructor.pk}/leave",
        {"starts_at": "2027-01-12T06:00:00+05:30", "ends_at": "2027-01-12T14:00:00+05:30"},
    )
    assert response.status_code == 201
    assert instructor_api.get("/api/instructors/me/today").json()["next_working_day"] == "2027-01-13"


def test_transition_rejects_cancelled_and_other_roles(api, log_in, office, suresh, lesson_factory):
    lesson = lesson_factory(suresh.instructor, status=LessonStatus.CANCELLED_BY_SCHOOL)
    path = f"/api/lessons/{lesson.pk}/complete"
    assert api.post(path, {}).status_code == 401
    assert log_in(office).post(path, {}).status_code == 403
    assert log_in(suresh).post(path, {}).status_code == 422
