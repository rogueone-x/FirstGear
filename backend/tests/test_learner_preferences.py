from .test_booking import free_times
from .test_drafts import accept, course, draft, record
from .test_slots import add_instructor, add_lesson, add_vehicle, at, enrol, starts


def weekly(kind, start, end):
    return {"kind": kind, "weekday": 1, "from_time": start, "to_time": end}


def test_profile_preferences_change_offered_slots(priya, office, log_in):
    client = log_in(priya)
    path = f"/api/learners/{priya.person_id}/profile"
    add_vehicle()
    add_instructor("Suresh", hours=("09:00", "12:00"), is_woman=False)
    woman = add_instructor("Deepa", hours=("09:00", "12:00"), is_woman=True)
    enrol(priya.person)
    assert starts(free_times(client, priya))[0] == at("09:00")

    response = client.put(path, {
        "pickup_address": "Palm Lane",
        "woman_instructor_must": True,
        "availability": [weekly("cant", "09:00", "10:00"), weekly("prefer", "11:00", "12:00")],
    }, format="json")
    assert response.status_code == 200, response.json()
    assert log_in(office).get(path).json() == response.json()
    assert response.json()["pickup_address"] == "Palm Lane"

    options = free_times(client, priya)
    assert starts(options)[0] == at("11:00")
    assert min(starts(options)) == at("10:00")
    assert {option["instructor"]["id"] for option in options} == {str(woman.pk)}


def test_office_updates_needs_and_existing_lesson_is_flagged_not_moved(priya, office, log_in):
    lesson = add_lesson(priya.person, add_instructor(is_woman=False), add_vehicle(), at("10:00"))
    path = f"/api/learners/{priya.person_id}/profile"
    client = log_in(priya)
    before = client.get(f"/api/learners/{priya.person_id}/lessons").json()["upcoming"]
    response = log_in(office).put(path, {
        "pickup_address": "Palm Lane",
        "woman_instructor_must": True,
        "availability": [weekly("cant", "10:30", "11:00")],
    }, format="json")
    assert response.status_code == 200
    warnings = client.get(path).json()["lesson_warnings"]
    assert len(warnings) == 1
    assert warnings[0]["lesson_id"] == str(lesson.pk)
    assert set(warnings[0]["reasons"]) == {
        "WOMAN_INSTRUCTOR", "LEARNER_AVAILABLE", "PICKUP_CHANGED",
    }
    assert client.get(f"/api/learners/{priya.person_id}/lessons").json()["upcoming"] == before


def test_profile_update_is_owner_scoped_and_rejects_reversed_hours(priya, rohan, suresh, log_in):
    path = f"/api/learners/{priya.person_id}/profile"
    data = {"pickup_address": "Palm Lane", "woman_instructor_must": True,
            "availability": [weekly("cant", "11:00", "10:00")]}
    for user in (rohan, suresh):
        assert log_in(user).put(path, data, format="json").status_code == 403
    client = log_in(priya)
    before = client.get(path).json()
    response = client.put(path, data, format="json")
    assert response.status_code == 422
    assert response.json()["field"] == "availability.0.to_time"
    assert client.get(path).json() == before


def test_draft_with_outdated_pickup_cannot_be_confirmed(priya, office, log_in):
    add_vehicle()
    add_instructor()
    course(priya, 1)
    record(log_in(office), priya)
    client = log_in(priya)
    scheduled = draft(client, priya)
    response = client.put(f"/api/learners/{priya.person_id}/profile", {
        "pickup_address": "Palm Lane", "pickup_area": "Palm Junction",
        "woman_instructor_must": False, "availability": [],
    }, format="json")
    assert response.status_code == 200
    assert response.json()["pickup_area"] == "Palm Junction"
    assert response.json()["lesson_warnings"][0]["reasons"] == ["PICKUP_CHANGED"]
    refused = accept(client, priya, scheduled)
    assert refused.status_code == 422
    assert "pick-up needs changed" in refused.json()["message"]
    assert draft(client, priya) == scheduled
