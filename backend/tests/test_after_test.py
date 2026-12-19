from datetime import timedelta

from licensing.models import RTOTest
from notifications.models import Message

from .test_driving_tests import OPENS, book, training  # noqa: F401
from .test_next_step import home
from .test_slots import at


def test_failure_rebooking_and_pass(
    settings,
    training, priya, office, rohan, log_in, clock, mailoutbox, django_capture_on_commit_callbacks,  # noqa: F811
):
    settings.DEFAULT_FROM_EMAIL = "FirstGear <school@example.com>"
    staff, learner = log_in(office), log_in(priya)
    priya.person.email = priya.email
    priya.person.save()
    key = f"driving-test-open:{priya.person_id}"

    def items():
        return {row["key"]: row for row in staff.get("/api/attention").json()}

    def record(test_id, result):
        with django_capture_on_commit_callbacks(execute=True):
            response = staff.post(f"/api/tests/{test_id}/result", {"result": result})
            assert response.status_code == 200, response.json()

    first = book(staff, priya).json()
    clock.set(at("11:15", OPENS))
    record(first["id"], "failed")
    failed = home(learner)["next_step"]
    assert failed["title"] == "Book extra lessons" and failed["target"] == "/learner/lessons#book"
    assert items()[key]["action"] == {
        "label": "Book a new date", "target": f"/office/learners/{priya.person_id}#book-test",
    }
    assert not mailoutbox
    tomorrow = OPENS + timedelta(days=1)
    second = book(staff, priya, tomorrow).json()
    assert second["attempt"] == 2 and key not in items()
    assert home(learner)["next_step"]["title"] == "Pay the rest before your test"
    clock.set(at("11:15", tomorrow))
    for _ in range(2):
        record(second["id"], "passed")
    data = home(learner)
    assert data["next_step"]["title"] == "Send a review"
    assert "Refresher" in data["next_step"]["detail"]
    assert data["next_step"]["target"].startswith("mailto:school@example.com?")
    assert len(data["banners"]) == len(mailoutbox) == 1
    assert mailoutbox[0].to == [priya.email] and "Refresher" in mailoutbox[0].body
    assert Message.objects.get(person=priya.person).email_status == "sent"
    assert staff.get("/api/business?period=month").json()["first_try"] == {"count": 0, "total": 1, "percent": 0}
    other = RTOTest.objects.create(person=rohan.person, test_on=tomorrow, kind="driving")
    record(other.pk, "passed")
    assert staff.get("/api/business?period=month").json()["first_try"] == {"count": 1, "total": 2, "percent": 50}
