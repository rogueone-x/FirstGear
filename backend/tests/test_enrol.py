import pytest

from common.demo.monday import seed_courses
from learners.models import Person

from .test_slots import add_instructor, add_vehicle


@pytest.fixture
def joining(office, log_in):
    person = Person.objects.create(name="Asha", phone="+919810000001")
    return log_in(office), f"/api/learners/{person.pk}", seed_courses()


def test_joining(joining, mailoutbox, api, log_in, priya):
    client, base, courses = joining
    add_vehicle()
    add_instructor()
    data = {"course": "car-learner", "payment_method": "upi"}
    assert log_in(priya).post(base + "/enrol", data).status_code == 403
    assert client.post(base + "/enrol", data).json()["field"] == "email"
    assert client.post(base + "/licences", {"number": "123", "issued_on": "2027-01-10"}).status_code == 201
    data["email"] = "asha@example.com"
    response = client.post(base + "/enrol", data)
    assert response.status_code == 201, response.json()
    assert response.json()["email_sent"]
    assert client.post(base + "/enrol", data).status_code == 409
    course = courses["car-learner"]
    course.price_paise = 900000
    course.included_lessons = 22
    course.save()
    bill = client.get(base + "/bill").json()
    assert bill["total_paise"] == 750000
    assert bill["balance_paise"] == 375000
    draft = client.get(base + "/draft").json()
    assert draft["status"] == "ready" and draft["lessons"]
    assert len(draft["lessons"]) + draft["still_to_schedule"] == 20
    assert len(mailoutbox) == 1 and mailoutbox[0].to == [data["email"]]
    token = mailoutbox[0].body.split("/set-password#")[1]
    password = "purple turtle bicycle 439"
    body = {"token": token, "password": password}
    assert api.post("/api/set-password", body).status_code == 204
    assert api.post("/api/set-password", body).status_code == 422
    assert api.post("/api/login", {"email": data["email"], "password": password}).json()["role"] == "learner"


def test_join_without_licence_or_payment(joining, mailoutbox, office):
    client, base, _ = joining
    data = {"course": "two-wheeler", "email": office.email.upper()}
    assert client.post(base + "/enrol", data).json()["field"] == "email"
    data["email"] = "asha@example.com"
    assert client.post(base + "/enrol", data).status_code == 201
    assert client.get(base + "/bill").json()["balance_paise"] == 350000
    assert client.get(base + "/draft").json()["id"] is None
    items = client.get(base + "/progress").json()["checklist"]
    assert [(i["kind"], i["done"], i["total"]) for i in items] == [("road_signs", 0, 1)]
    assert len(mailoutbox) == 1


def test_refresher(joining, clock, api, mailoutbox):
    client, base, _ = joining
    Person.objects.update(email="known@example.com")
    data = {"course": "refresher"}
    assert client.post(base + "/enrol", data).json()["field"] == "lessons"
    client.post(base + "/licences", {"number": "123", "kind": "full", "issued_on": "2025-01-01",
                                     "expires_on": "2030-01-01"})
    response = client.post(base + "/enrol", {**data, "lessons": 3}).json()
    assert response["price_paise"] == 210000 and response["included_lessons"] == 3
    assert mailoutbox[0].to == ["known@example.com"]
    clock.advance(hours=24)
    token = mailoutbox[0].body.split("#")[1]
    assert api.post("/api/set-password", {"token": token, "password": "purple turtle bicycle 439"}).json()["field"] == "token"
