from datetime import timedelta

import pytest

from accounts.models import Role, User

from .conftest import PASSWORD
from .test_booking import free_times, selection
from .test_slots import TUESDAY, add_instructor, add_vehicle, at, enrol


@pytest.mark.parametrize("action", ["early", "late", "school", "no-show", "complete"])
def test_extra(priya, office, log_in, clock, mailoutbox, action):
    add_vehicle()
    instructor = add_instructor()
    teacher = User.objects.create_user("teacher@example.com", PASSWORD, Role.INSTRUCTOR,
                                       instructor=instructor)
    row = enrol(priya.person)
    row.included_lessons = 1
    row.save()
    client = log_in(priya)
    base = f"/api/learners/{priya.person_id}"
    path = "/api/lessons"
    course = selection(priya, free_times(client, priya, TUESDAY + timedelta(days=1))[0])
    extra = {**selection(priya, free_times(client, priya)[0]), "kind": "extra"}
    assert client.get(base + "/lessons").json()["extra_price_paise"] is None
    assert client.post(path, extra).json()["field"] == "kind"
    assert client.post(path, course).status_code == 201
    assert client.get(base + "/lessons").json()["extra_price_paise"] == 45000
    result = client.post(path, extra)
    assert result.status_code == 201, result.json()
    assert client.post(path, extra).status_code == 409
    bill = client.get(base + "/bill").json()
    assert bill["total_paise"] == 45001
    assert bill["school_charges"][-1]["gst_paise"] == 6864
    url = f"{path}/{result.json()['id']}/"
    if action in ("complete", "no-show"):
        clock.set(at("10:15"))
        assert log_in(teacher).post(url + action).status_code == 200
    else:
        clock.set(at("07:00" if action == "early" else "07:01"))
        if action == "late":
            assert client.post(url + "cancel", {"expected_keeps_charge": False}).status_code == 409
        actor = log_in(office) if action == "school" else client
        assert actor.post(url + "cancel", {"reason": "Unavailable"}).status_code == 200
        assert actor.post(url + "cancel", {"reason": "Unavailable"}).status_code == 422
    assert client.get(base + "/bill").json()["total_paise"] == (
        1 if action in ("early", "school") else 45001
    )
    assert client.get("/api/learners/me/home").json()["lessons_left"] == 1
    assert client.get(base + "/lessons").json()["still_to_schedule"] == 0
    assert not mailoutbox
