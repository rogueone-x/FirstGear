from accounts.models import Role, User
from instructors.models import Instructor
from learning.models import Skill

from .conftest import PASSWORD
from .test_instructor_today import lesson_factory  # noqa: F401
from .test_slots import add_lesson, at


def test_confirm_and_withdraw(office, suresh, log_in, lesson_factory, clock, mailoutbox):  # noqa: F811
    lesson = lesson_factory(suresh.instructor)
    user = User.objects.create_user("learner@example.com", PASSWORD, Role.LEARNER, person=lesson.person)
    learner, school, teacher = map(log_in, (user, office, suresh))
    base = f"/api/learners/{lesson.person_id}"
    path = base + "/test-ready"
    for client in (teacher, learner, school):
        assert client.post(path, {"confirmed": True}).status_code == 403
    skills = list(Skill.objects.filter(vehicle_type="car"))

    def rate(row, values):
        ratings = [{"skill_id": str(skill.pk), "rating": value} for skill, value in zip(skills, values)]
        response = teacher.post(f"/api/lessons/{row.pk}/complete", {"ratings": ratings}, format="json")
        assert response.status_code == 200, response.json()

    def status(client):
        return client.get(base + "/progress").json()["test_ready"]

    rate(lesson, ["confident"])
    assert not status(teacher)["suggested"]
    for hour, values in [("10:00", ["needs_work"] + ["confident"] * 8), ("12:00", ["getting_there"])]:
        clock.set(at(hour))
        row = add_lesson(lesson.person, lesson.instructor, lesson.vehicle, at(hour), enrolment=lesson.enrolment)
        rate(row, values)
        assert status(teacher)["suggested"] == (hour == "12:00")
    assert status(learner)["confirmed_by"] is None
    assert teacher.post(path, {"confirmed": True}).status_code == 204
    other = User.objects.create_user("other@example.com", PASSWORD, Role.INSTRUCTOR,
                                     instructor=Instructor.objects.create(name="Other"))
    assert log_in(other).post(path, {"confirmed": False}).status_code == 403
    for client in (learner, school):
        assert status(client)["confirmed_by"] == "Suresh"
        assert client.post(path, {"confirmed": False}).status_code == 403
    assert teacher.post(path, {"confirmed": False}).status_code == 204
    assert status(learner)["confirmed_by"] is None
    assert not mailoutbox
