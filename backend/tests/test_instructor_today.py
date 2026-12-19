from datetime import datetime, time, timedelta

import pytest

from courses.models import Course, Enrolment
from fleet.models import Vehicle
from instructors.models import Instructor, Leave, Shift
from learners.models import Person
from learning.models import SkillRating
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


@pytest.mark.parametrize("bad", ["unknown", "duplicate", "wrong_vehicle", "bad_level"])
def test_invalid_ratings_refuse_entire_completion(log_in, suresh, lesson_factory, bad):
    lesson = lesson_factory(suresh.instructor)
    scooter = lesson_factory(suresh.instructor, offset=90)
    scooter.vehicle.type = "scooter"
    scooter.vehicle.save()
    client = log_in(suresh)
    car, scooter = client.get("/api/instructors/me/today").json()["lessons"]
    assert len(car["skills"]) == 9 and len(scooter["skills"]) == 7
    assert {s["vehicle_type"] for s in scooter["skills"]} == {"scooter"}
    first = {"skill_id": car["skills"][0]["id"], "rating": "needs_work"}
    second = {
        "unknown": {**first, "skill_id": "999999"},
        "duplicate": first,
        "wrong_vehicle": {**first, "skill_id": scooter["skills"][0]["id"]},
        "bad_level": {**first, "rating": "excellent"},
    }[bad]
    response = client.post(
        f"/api/lessons/{lesson.pk}/complete", {"ratings": [first, second], "note": "Do not save"}
    )
    assert response.status_code == 422
    assert response.json()["field"].split(".")[0] == "ratings"
    lesson.refresh_from_db()
    assert lesson.status == LessonStatus.CONFIRMED
    assert not lesson.uses_lesson and not lesson.note and not SkillRating.objects.exists()


def test_latest_skills_handover_and_progress(log_in, suresh, lesson_factory, clock, mailoutbox):
    first = lesson_factory(suresh.instructor)
    second = lesson_factory(suresh.instructor, offset=90)
    third = lesson_factory(Instructor.objects.create(name="Deepa"), offset=180)
    for lesson in (second, third):
        lesson.person = first.person
        lesson.enrolment = first.enrolment
        lesson.save()
    client = log_in(suresh)
    today = "/api/instructors/me/today"
    url = f"/api/learners/{first.person_id}/progress"
    initial = client.get(today).json()["lessons"][0]
    assert initial["new_to_you"] and initial["last_note"] is None
    initial_progress = client.get(url).json()
    assert initial_progress == {"skills": [], "notes": [], "checklist": [], "test_ready": {
        "can_change": False, "suggested": False, "confirmed_by": None, "confirmed_at": None,
    }}
    skills = initial["skills"]
    ratings = [
        {"skill_id": skill["id"], "rating": rating}
        for skill, rating in zip(
            skills, ["confident", "getting_there", "needs_work", "needs_work", "needs_work"]
        )
    ]
    path = f"/api/lessons/{first.pk}/complete"
    assert client.post(path, {"ratings": ratings, "note": "Brake earlier"}).status_code == 200
    assert client.post(path, {"ratings": ratings}).status_code == 422
    next_lesson = client.get(today).json()["lessons"][1]
    assert not next_lesson["new_to_you"]
    assert [s["name"] for s in next_lesson["skills"][:3]] == [
        "Braking",
        "Mirrors and signals",
        "Lane discipline",
    ]
    clock.advance(minutes=90)
    updated = {**ratings[2], "rating": "confident"}
    assert (
        client.post(
            f"/api/lessons/{second.pk}/complete", {"ratings": [updated], "note": "Much better"}
        ).status_code
        == 200
    )
    data = client.get(url).json()
    assert [s["rating"] for s in data["skills"]] == [
        "needs_work",
        "needs_work",
        "getting_there",
        "confident",
        "confident",
    ]
    assert [n["note"] for n in data["notes"]] == ["Much better", "Brake earlier"]
    suresh.instructor = third.instructor
    suresh.save()
    handover = log_in(suresh).get(today).json()["lessons"][0]
    assert handover["new_to_you"] and handover["last_note"] == "Much better"
    assert handover["skills"][:5] == data["skills"]
    assert mailoutbox == []


def test_progress_is_private(api, log_in, priya, rohan, office, suresh):
    path = f"/api/learners/{priya.person_id}/progress"
    assert api.get(path).status_code == 401
    assert log_in(rohan).get(path).status_code == 403
    assert log_in(suresh).get(path).status_code == 403
    assert log_in(priya).get(path).status_code == 200
    assert log_in(office).get(path).status_code == 200
    assert log_in(office).get("/api/learners/999999/progress").status_code == 404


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
    assert (
        instructor_api.get("/api/instructors/me/today").json()["next_working_day"] == "2027-01-12"
    )
    response = log_in(office).post(
        f"/api/instructors/{instructor.pk}/leave",
        {"starts_at": "2027-01-12T06:00:00+05:30", "ends_at": "2027-01-12T14:00:00+05:30"},
    )
    assert response.status_code == 201
    assert (
        instructor_api.get("/api/instructors/me/today").json()["next_working_day"] == "2027-01-13"
    )


def test_transition_rejects_cancelled_and_other_roles(api, log_in, office, suresh, lesson_factory):
    lesson = lesson_factory(suresh.instructor, status=LessonStatus.CANCELLED_BY_SCHOOL)
    path = f"/api/lessons/{lesson.pk}/complete"
    assert api.post(path, {}).status_code == 401
    assert log_in(office).post(path, {}).status_code == 403
    assert log_in(suresh).post(path, {}).status_code == 422
