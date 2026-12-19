from datetime import timedelta

from finance.models import Payment
from learning.models import DrivingReadiness

from .test_documents import image
from .test_drafts import accept, course, draft, path, record
from .test_driving_tests import OPENS, book, training  # noqa: F401
from .test_slots import add_instructor, add_vehicle


def home(client):
    return client.get("/api/learners/me/home").json()


def test_joining_practice_draft_next_lesson_and_readiness(priya, office, log_in, settings, tmp_path, clock):
    settings.MEDIA_ROOT = tmp_path
    learner, staff = log_in(priya), log_in(office)
    instructor = add_instructor()
    add_vehicle()
    row = course(priya, 20)
    for kind in ["id", "address", "photo", "signature"]:
        assert home(learner)["next_step"]["title"] == "Finish joining"
        assert learner.post(path(priya) + "/documents", {"file": image(), "kind": kind},
                            format="multipart").status_code == 201
    step = home(learner)["next_step"]
    assert step["title"] == "Prepare for your learner's licence test" and step["target"].endswith("#practice")
    record(staff, priya)
    scheduled = draft(learner, priya)
    assert home(learner)["next_step"]["title"] == "Your 20 lessons are ready"
    row.refresh_from_db()
    row.signed_at = None
    row.save()
    assert home(learner)["next_step"]["title"] == "Finish joining"
    row.signed_at = clock.now()
    row.save()
    assert accept(learner, priya, scheduled).status_code == 200
    data = home(learner)
    assert data["next_step"]["title"] == "Take your next lesson"
    assert data["next_step"]["target"].endswith("#lesson-" + data["next_lesson"]["id"])
    assert data["tracks"]["training"] == "Lesson 1 of 20"
    DrivingReadiness.objects.create(enrolment=row, instructor=instructor, confirmed_at=clock.now())
    assert home(learner)["next_step"]["title"] == "We're booking your driving test"


def test_test_beats_joining_and_payment_beats_test_at_seven_days(training, office, priya, log_in, clock):  # noqa: F811
    learner = log_in(priya)
    assert book(log_in(office), priya, OPENS + timedelta(days=2)).status_code == 201
    booked = home(learner)["next_step"]
    assert booked["title"] == "Driving test booked" and "19 January, 10:10 AM · Practice car" in booked["detail"]
    clock.advance(days=1)
    assert home(learner)["next_step"]["title"] == "Pay the rest before your test"
    Payment.objects.create(person=priya.person, amount_paise=1, method="upi", received_by=office)
    assert home(learner)["next_step"] == booked
