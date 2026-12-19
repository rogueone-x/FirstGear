from accounts.models import Role, User
from finance.models import Payment
from learning.models import Skill, SkillRating

from .conftest import PASSWORD
from .test_instructor_today import lesson_factory  # noqa: F401


def test_shared_response_and_revocation(api, office, suresh, log_in, lesson_factory, mailoutbox):  # noqa: F811
    lesson = lesson_factory(suresh.instructor, status="completed")
    lesson.note = "Private instructor note"
    lesson.uses_lesson = True
    lesson.save()
    skill = Skill.objects.filter(vehicle_type="car").first()
    SkillRating.objects.create(lesson=lesson, skill=skill, rating="confident")
    person = lesson.person
    person.name = "Asha PrivateSurname"
    person.save()
    Payment.objects.create(person=person, amount_paise=35000, method="upi", received_by=office)
    learner = log_in(User.objects.create_user("private@example.com", PASSWORD, Role.LEARNER, person=person))
    path = "/api/learners/me/share-link"
    progress = f"/api/learners/{person.pk}/progress"
    assert api.post(path).status_code == 401
    for user in (office, suresh):
        client = log_in(user)
        assert client.post(path).status_code == client.delete(path).status_code == 403
        assert "sharing" not in client.get(progress).json()
    expected = {"first_name": "Asha", "lessons_left": 19, "balance_due_paise": 715000,
                "next_step": "Finish joining",
                "skills": [{"name": skill.name, "rating": "confident"}]}
    assert learner.get(progress).json()["sharing"] == {"preview": expected, "url": None}

    def create():
        url = learner.post(path).json()["url"]
        assert learner.get(progress).json()["sharing"]["url"] == url
        token = url.split("/p/")[1]
        assert len(token) == 43
        return "/api/shared/" + token

    first = create()
    response = api.get(first)
    assert response.json() == expected and response["Cache-Control"] == "no-store"
    for secret in (person.phone, person.pickup_address, "PrivateSurname", "Private instructor note",
                   "document", "payment", "upi", "private@example.com", "35000"):
        assert secret.encode() not in response.content
    assert learner.delete(path).status_code == 204
    assert api.get(first).json()["message"] == "This link is no longer active"
    second = create()
    third = create()
    assert first != second != third
    for url in (first, second, "/api/shared/unknown"):
        assert api.get(url).status_code == 410
    assert api.get(third).json() == expected
    assert not mailoutbox
