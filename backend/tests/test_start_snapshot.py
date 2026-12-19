from datetime import datetime

import pytest
from django.core.management import call_command

from accounts.models import Role, User
from common import clock
from common.demo.monday import load_monday, load_start
from courses.models import Course
from documents.models import Document
from fleet.models import Vehicle
from instructors.models import Instructor, Shift
from learners.models import Person
from scheduling.models import Lesson

from .test_documents import image
from .test_monday_snapshot import client_for, demo_mode, demo_office, mode  # noqa: F401


@pytest.mark.parametrize("loader", [load_start, load_monday])
def test_empty_school(loader, transactional_db, demo_mode):  # noqa: F811
    call_command("flush", interactive=False, verbosity=0)
    assert not User.objects.exists() and not Course.objects.exists()
    assert loader().role == Role.OFFICE
    assert Course.objects.count() == 4 and Vehicle.objects.count() == 18
    assert Instructor.objects.count() == 10 and Shift.objects.count() == 70
    assert Person.objects.filter(name="Priya").exists() == (loader == load_monday)


def test_joining_twice(demo_office, api, mailoutbox, settings, tmp_path):  # noqa: F811
    settings.MEDIA_ROOT = tmp_path
    office = demo_office
    for take in (1, 2):
        loaded = office.post("/api/demo/load", {"snapshot": "start"}).json()
        assert loaded["snapshot"] == "start" and loaded["role"] == "office"
        assert loaded["now"] == "2026-12-21T10:00:00+05:30"
        assert clock.now() == datetime.fromisoformat(loaded["now"])
        assert not Person.objects.exists() and not User.objects.filter(role="learner").exists()
        assert not Lesson.objects.exists() and not Document.objects.exists()
        assert office.get("/api/me").status_code == 401
        office = client_for(loaded["token"])
        email = "priya@example.invalid"
        enquiry = office.post("/api/enquiries", {
            "name": "Priya", "phone": "0000000102", "email": email, "source": "call",
            "wants": "car", "self_reported_licence_status": "learners",
        })
        assert enquiry.status_code == 201 and enquiry.json()["is_enquiry"]
        path = "/api/learners/" + enquiry.json()["id"]
        assert office.post(path + "/licences", {
            "number": "DEMO-PRIYA", "issued_on": "2026-12-18",
        }).status_code == 201
        response = office.post(path + "/enrol", {"course": "car-licence", "payment_method": "upi"})
        assert response.status_code == 201 and response.json()["included_lessons"] == 20
        assert len(mailoutbox) == take and mailoutbox[-1].to == [email]
        token = mailoutbox[-1].body.split("/set-password#")[1]
        password = "three little bicycles 781"
        assert api.post("/api/set-password", {"token": token, "password": password}).status_code == 204
        login = api.post("/api/login", {"email": email, "password": password}).json()
        learner = client_for(login["token"])
        assert learner.get(path + "/bill").json()["balance_paise"] == 525000
        for kind in ["id", "address", "photo", "signature"]:
            assert learner.post(path + "/documents", {"kind": kind, "file": image()},
                                format="multipart").status_code == 201
        assert learner.get(path + "/documents").json()["signed_at"] == loaded["now"]
        assert learner.get("/api/learners/me/home").json()["next_step"]["title"] == "Your 20 lessons are ready"
        draft = learner.get(path + "/draft").json()
        assert draft["status"] == "ready" and len(draft["lessons"]) == 20
        accepted = learner.post(path + "/draft/accept", {"draft_id": draft["id"]})
        assert accepted.status_code == 200 and accepted.json()["status"] == "accepted"
        lessons = learner.get(path + "/lessons").json()["upcoming"]
        assert len(lessons) == 20 and all(row["status"] == "confirmed" for row in lessons)
