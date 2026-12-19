import pytest

from courses.models import Course, Enrolment
from learners.models import Person

pytestmark = pytest.mark.django_db

DATA = {
    "name": "Asha",
    "phone": "9876543210",
    "email": "asha@example.invalid",
    "source": "call",
    "wants": "car",
    "self_reported_licence_status": "learners",
    "pickup_address": "Demo Street",
}


@pytest.fixture
def office_api(log_in, office):
    return log_in(office)


@pytest.mark.parametrize("status", ["none", "learners", "full"])
def test_create_and_open_enquiry(office_api, mailoutbox, status):
    data = {**DATA, "self_reported_licence_status": status}
    response = office_api.post("/api/enquiries", data)
    assert response.status_code == 201
    person = response.json()
    assert {key: person[key] for key in data} == {**data, "phone": "+919876543210"}
    assert person["is_enquiry"] and person["follow_ups"] == []
    assert office_api.get(f"/api/enquiries/{person['id']}").json() == person
    assert mailoutbox == []


@pytest.mark.parametrize("status", [None, "unknown", "expired"])
def test_new_enquiry_requires_reported_status(office_api, status):
    data = DATA.copy()
    if status is None:
        del data["self_reported_licence_status"]
    else:
        data["self_reported_licence_status"] = status
    response = office_api.post("/api/enquiries", data)
    assert response.status_code == 422
    assert response.json()["field"] == "self_reported_licence_status"
    assert not Person.objects.exists()


@pytest.mark.parametrize(
    "phone",
    [
        "9876543210",
        "09876543210",
        "919876543210",
        "+919876543210",
        "+91 98765-43210",
        "(+91) 98765 43210",
        "98765.43210",
        "0091 98765 43210",
        "+91 (0) 98765 43210",
    ],
)
def test_known_phone_opens_existing_record(office_api, phone):
    created = office_api.post("/api/enquiries", DATA).json()
    changed = {**DATA, "phone": phone, "name": "Different", "self_reported_licence_status": "full"}
    result = office_api.post("/api/enquiries", changed)
    assert result.status_code == 409
    assert result.json()["code"] == "ALREADY_EXISTS"
    assert result.json()["options"] == [created]
    assert Person.objects.count() == 1
    assert office_api.get(f"/api/enquiries/{created['id']}").json() == created


@pytest.mark.parametrize("phone", ["123", "++919876543210", "abc9876543210", "+44 9876543210"])
def test_invalid_phone(office_api, phone):
    response = office_api.post("/api/enquiries", {**DATA, "phone": phone})
    assert response.status_code == 422
    assert response.json()["field"] == "phone"
    assert not Person.objects.exists()


def test_follow_up_appears_at_24_hours_and_disappears(office_api, office, clock, mailoutbox):
    person = office_api.post("/api/enquiries", DATA).json()
    key = f"enquiry-follow-up:{person['id']}"
    clock.advance(hours=23, minutes=59, seconds=59)
    assert key not in [item["key"] for item in office_api.get("/api/attention").json()]
    clock.advance(seconds=1)
    item = next(item for item in office_api.get("/api/attention").json() if item["key"] == key)
    assert item["urgency"] == "now"
    assert item["action"]["target"] == f"/office/learners/enquiries/{person['id']}"
    follow_up = office_api.post(f"/api/enquiries/{person['id']}/follow-ups", {"note": "Called"})
    assert follow_up.status_code == 201
    assert follow_up.json()["by"]["email"] == office.email
    assert key not in [item["key"] for item in office_api.get("/api/attention").json()]
    detail = office_api.get(f"/api/enquiries/{person['id']}").json()
    assert [row["note"] for row in detail["follow_ups"]] == ["Called"]
    assert mailoutbox == []


def test_enrolled_person_is_not_an_unfollowed_enquiry(office_api, clock):
    person = office_api.post("/api/enquiries", DATA).json()
    course = Course.objects.create(
        code="car",
        name="Car",
        price_paise=750000,
        included_lessons=20,
        lesson_minutes=45,
        vehicle_type="car",
    )
    Enrolment.objects.create(
        person_id=person["id"],
        course=course,
        price_paise=750000,
        included_lessons=20,
    )
    clock.advance(hours=24)
    assert f"enquiry-follow-up:{person['id']}" not in [
        item["key"] for item in office_api.get("/api/attention").json()
    ]
    assert not office_api.get(f"/api/enquiries/{person['id']}").json()["is_enquiry"]


def test_api_requires_office(api, log_in, priya, suresh, office_api):
    person = office_api.post("/api/enquiries", DATA).json()
    paths = [
        ("post", "/api/enquiries", DATA),
        ("get", f"/api/enquiries/{person['id']}", None),
        ("post", f"/api/enquiries/{person['id']}/follow-ups", {"note": "Called"}),
    ]
    for method, path, body in paths:
        assert getattr(api, method)(path, body).status_code == 401
        for user in (priya, suresh):
            assert getattr(log_in(user), method)(path, body).status_code == 403


def test_known_learner_also_returns_existing_person(office_api, priya):
    response = office_api.post("/api/enquiries", {**DATA, "phone": priya.person.phone})
    assert response.status_code == 409
    assert response.json()["options"][0]["id"] == str(priya.person_id)
    assert response.json()["options"][0]["self_reported_licence_status"] == "unknown"


def test_no_note_and_unknown_person_are_refused(office_api):
    person = office_api.post("/api/enquiries", DATA).json()
    assert (
        office_api.post(f"/api/enquiries/{person['id']}/follow-ups", {"note": " "}).status_code
        == 422
    )
    assert office_api.get("/api/enquiries/999999").status_code == 404
    assert (
        office_api.post("/api/enquiries/999999/follow-ups", {"note": "Called"}).status_code == 404
    )
