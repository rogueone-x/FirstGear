"""The public enquiry form, and what Office sees of it."""

import pytest
from django.core.cache import cache

from common.demo.monday import seed_courses
from crm.models import RepeatEnquiry
from learners.models import Person

pytestmark = pytest.mark.django_db

DATA = {
    "name": "Asha",
    "phone": "98765 43210",
    "email": "asha@example.invalid",
    "wants": "car",
    "self_reported_licence_status": "none",
}


@pytest.fixture(autouse=True)
def fresh_limits():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def office_api(log_in, office):
    return log_in(office)


def items(client, kind):
    return [item for item in client.get("/api/attention").json() if item["kind"] == kind]


def detail(client, person):
    return client.get(f"/api/enquiries/{person.pk}").json()


def test_new_person_becomes_a_website_enquiry(api, office_api, mailoutbox, clock):
    response = api.post("/api/join", DATA)
    assert response.status_code == 204 and not response.content
    person = Person.objects.get()
    shown = detail(office_api, person)
    assert shown["source"] == "website" and shown["phone"] == "+919876543210"
    assert shown["is_enquiry"] and shown["repeats"] == []
    assert not hasattr(person, "user") and mailoutbox == []

    item, = items(office_api, "enquiry-follow-up")
    assert item["urgency"] == "soon" and "New website enquiry" in item["title"]
    clock.advance(hours=24)
    item, = items(office_api, "enquiry-follow-up")
    assert item["urgency"] == "now"
    office_api.post(f"/api/enquiries/{person.pk}/follow-ups", {"note": "Called"})
    assert items(office_api, "enquiry-follow-up") == []


def test_email_is_optional_and_source_cannot_be_chosen(api, office_api):
    data = {key: value for key, value in DATA.items() if key != "email"}
    assert api.post("/api/join", {**data, "source": "call"}).status_code == 204
    assert Person.objects.get().source == "website"
    office = {**DATA, "phone": "9876500000", "source": "website"}
    assert office_api.post("/api/enquiries", office).json()["field"] == "source"


@pytest.mark.parametrize(
    "field, value",
    [("name", " "), ("phone", "123"), ("email", "asha"), ("wants", "bus"),
     ("self_reported_licence_status", "unknown")],
)
def test_bad_details_name_the_field(api, field, value):
    response = api.post("/api/join", {**DATA, field: value})
    assert response.status_code == 422 and response.json()["field"] == field
    assert not Person.objects.exists()


def test_known_learner_is_not_revealed_or_changed(api, office_api, priya, clock):
    course = seed_courses()["car-learner"]
    priya.person.enrolments.create(course=course, price_paise=1, included_lessons=20)
    before = Person.objects.filter(pk=priya.person_id).values().get()
    known = api.post("/api/join", {**DATA, "phone": priya.person.phone})
    new = api.post("/api/join", DATA)
    assert (known.status_code, known.content) == (new.status_code, new.content)
    assert Person.objects.filter(pk=priya.person_id).values().get() == before

    item, = items(office_api, "repeat-enquiry")
    assert item["urgency"] == "soon" and item["title"] == "Priya got in touch again"
    assert item["context"]["subject"] == "learner"
    assert item["action"]["target"] == f"/office/learners/{priya.person_id}"
    clock.advance(hours=24)
    assert items(office_api, "repeat-enquiry")[0]["urgency"] == "now"

    repeat, = detail(office_api, priya.person)["repeats"]
    assert repeat["name"] == "Asha" and repeat["handled_at"] is None
    path = f"/api/enquiries/{priya.person_id}/repeats/{repeat['id']}/handled"
    handled = office_api.post(path, {"note": "Wants a car next"}).json()
    assert handled["handled_by"] == "office@example.com" and handled["note"] == "Wants a car next"
    assert items(office_api, "repeat-enquiry") == []
    # A second click changes nothing.
    assert office_api.post(path, {"note": "Other"}).json() == handled


def test_newer_repeat_replaces_the_open_one(api, office_api, priya, clock):
    Person.objects.filter(pk=priya.person_id).update(source="call")
    office_api.post(f"/api/enquiries/{priya.person_id}/follow-ups", {"note": "Called"})
    data = {**DATA, "phone": priya.person.phone}
    api.post("/api/join", data)
    first, = detail(office_api, priya.person)["repeats"]
    clock.advance(hours=2)
    api.post("/api/join", {**data, "wants": "scooter"})
    second, = detail(office_api, priya.person)["repeats"]
    assert second["wants"] == "scooter" and second["created_at"] == first["created_at"]

    path = f"/api/enquiries/{priya.person_id}/repeats"
    stale = office_api.post(f"{path}/{first['id']}/handled", {})
    assert stale.status_code == 409 and stale.json()["code"] == "CHANGED"
    assert len(items(office_api, "repeat-enquiry")) == 1
    assert office_api.post(f"{path}/{second['id']}/handled", {}).status_code == 200
    api.post("/api/join", data)
    assert len(detail(office_api, priya.person)["repeats"]) == 2
    assert items(office_api, "repeat-enquiry")[0]["context"]["subject"] == "enquiry"


@pytest.mark.parametrize("answer", ["follow-up", "enrol"])
def test_first_call_also_answers_a_repeat(api, office_api, answer):
    api.post("/api/join", DATA)
    api.post("/api/join", {**DATA, "wants": "scooter"})
    person = Person.objects.get()
    assert person.wants == "car" and len(detail(office_api, person)["repeats"]) == 1
    assert len(items(office_api, "enquiry-follow-up")) == 1
    assert items(office_api, "repeat-enquiry") == []
    if answer == "follow-up":
        done = office_api.post(f"/api/enquiries/{person.pk}/follow-ups", {"note": "Called"})
    else:
        seed_courses()
        done = office_api.post(f"/api/learners/{person.pk}/enrol", {"course": "car-learner"})
    assert done.status_code == 201
    assert items(office_api, "repeat-enquiry") == items(office_api, "enquiry-follow-up") == []
    assert detail(office_api, person)["repeats"][0]["handled_by"] == "office@example.com"


def test_office_can_correct_the_email_when_enrolling(api, office_api, mailoutbox):
    seed_courses()
    api.post("/api/join", {**DATA, "email": "typo@example.invalid"})
    person = Person.objects.get()
    data = {"course": "car-learner", "email": "asha@example.com"}
    assert office_api.post(f"/api/learners/{person.pk}/enrol", data).status_code == 201
    person.refresh_from_db()
    assert person.email == person.user.email == "asha@example.com"
    assert [mail.to for mail in mailoutbox] == [["asha@example.com"]]


def test_bots_are_discarded_quietly(api):
    assert api.post("/api/join", {**DATA, "homepage": "https://spam.example"}).status_code == 204
    assert not Person.objects.exists()


def test_limit_is_per_address_and_counts_complete_forms(api, clock):
    def send(number, address="203.0.113.7", forged="198.51.100.1", **data):
        return api.post(
            "/api/join", {**DATA, "phone": f"98765000{number:02}", **data},
            HTTP_X_FORWARDED_FOR=f"{forged}, {address}",
        )

    for number in range(12):
        assert send(number, name="").status_code == 422
    for number in range(10):
        assert send(number).status_code == 204
    refused = send(10, forged="198.51.100.2")
    assert refused.status_code == 429 and refused.json()["code"] == "TOO_MANY_REQUESTS"
    assert Person.objects.count() == 10
    assert send(11, address="203.0.113.8").status_code == 204
    clock.advance(hours=1)
    assert send(12).status_code == 204


def test_only_office_handles_repeats(api, log_in, priya, suresh):
    api.post("/api/join", {**DATA, "phone": priya.person.phone})
    path = f"/api/enquiries/{priya.person_id}/repeats/{RepeatEnquiry.objects.get().pk}/handled"
    assert api.post(path, {}).status_code == 401
    for user in (priya, suresh):
        assert log_in(user).post(path, {}).status_code == 403


def test_someone_can_ask_to_learn_both(api, office_api):
    api.post("/api/join", {**DATA, "wants": "both"})
    api.post("/api/join", {**DATA, "wants": "both"})
    shown = detail(office_api, Person.objects.get())
    assert shown["wants"] == shown["repeats"][0]["wants"] == "both"
