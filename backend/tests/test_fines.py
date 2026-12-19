from datetime import datetime

import pytest

from fleet.models import Fine, Vehicle
from scheduling.models import Lesson

from .conftest import IST

pytestmark = pytest.mark.django_db


@pytest.fixture
def client(log_in, office):
    return log_in(office)


@pytest.fixture
def car(db):
    return Vehicle.objects.create(name="Car 7", type="car", model="Demo", registration="FINE-7")


@pytest.fixture
def lesson(car, priya, suresh):
    return Lesson.objects.create(
        vehicle=car, person=priya.person, instructor=suresh.instructor,
        starts_at=datetime(2027, 1, 11, 7, 15, tzinfo=IST),
        ends_at=datetime(2027, 1, 11, 8, tzinfo=IST),
        has_pickup=True, kind="course", status="confirmed",
    )


def fine(client, car, at="2027-01-11T07:00:00+05:30"):
    return client.post("/api/fines", {
        "vehicle_id": car.pk, "happened_at": at, "amount_paise": 125000,
        "reason": "Traffic signal",
    })


def test_pickup_boundary_suggests_real_lesson_without_assigning_responsibility(
    client, car, lesson, mailoutbox,
):
    response = fine(client, car)
    assert response.status_code == 201, response.json()
    item = response.json()
    assert item["suggested_lesson"] == {
        "id": str(lesson.pk),
        "learner": {"id": str(lesson.person_id), "name": "Priya"},
        "instructor": {"id": str(lesson.instructor_id), "name": "Suresh"},
        "starts_at": "2027-01-11T07:15:00+05:30",
        "ends_at": "2027-01-11T08:00:00+05:30",
        "pickup_starts_at": "2027-01-11T07:00:00+05:30",
    }
    assert item["lesson"] is None
    assert item["confirmed_at"] is None
    assert item["responsible_note"] == ""
    assert client.get(f"/api/vehicles/{car.pk}").json()["fines"] == [item]
    assert client.get("/api/vehicles").json()[0]["fines"] == [item]
    assert Fine.objects.get(pk=item["id"]).lesson_id is None
    assert mailoutbox == []

    assert fine(client, car, "2027-01-11T06:59:59+05:30").json()["suggested_lesson"] is None
    assert fine(client, car, "2027-01-11T08:00:00+05:30").json()["suggested_lesson"] is None


def test_confirm_suggestion_and_correct_to_other_lesson(client, car, lesson, rohan, mailoutbox):
    other = Lesson.objects.create(
        vehicle=car, person=rohan.person, instructor=lesson.instructor,
        starts_at=datetime(2027, 1, 11, 9, tzinfo=IST),
        ends_at=datetime(2027, 1, 11, 9, 45, tzinfo=IST),
        kind="course", status="completed",
    )
    first = fine(client, car).json()
    response = client.post(f"/api/fines/{first['id']}/confirm", {"lesson_id": lesson.pk})
    assert response.status_code == 200, response.json()
    assert response.json()["lesson"]["learner"]["name"] == "Priya"
    assert response.json()["suggested_lesson"] is None
    assert response.json()["confirmed_at"] == "2027-01-11T06:15:00+05:30"
    assert client.get(f"/api/vehicles/{car.pk}").json()["fines"][0]["lesson"]["id"] == str(lesson.pk)

    second = fine(client, car).json()
    corrected = client.post(f"/api/fines/{second['id']}/confirm", {"lesson_id": other.pk})
    assert corrected.status_code == 200, corrected.json()
    assert corrected.json()["lesson"]["learner"]["name"] == "Rohan"
    assert client.post(f"/api/fines/{second['id']}/confirm", {"lesson_id": lesson.pk}).status_code == 422
    assert Fine.objects.get(pk=second["id"]).lesson_id == other.pk
    assert mailoutbox == []


def test_no_match_can_be_confirmed_with_note(client, car, lesson, mailoutbox):
    item = fine(client, car, "2027-01-11T10:00:00+05:30").json()
    assert item["suggested_lesson"] is None
    response = client.post(f"/api/fines/{item['id']}/confirm", {
        "responsible_note": "Office driver on errand",
    })
    assert response.status_code == 200, response.json()
    assert response.json()["lesson"] is None
    assert response.json()["responsible_note"] == "Office driver on errand"
    assert response.json()["confirmed_at"] is not None
    assert client.get("/api/vehicles").json()[0]["fines"][0]["responsible_note"] == "Office driver on errand"
    assert mailoutbox == []


def test_no_pickup_or_cancelled_lesson_is_not_matched_in_buffer(client, car, lesson):
    lesson.has_pickup = False
    lesson.save(update_fields=["has_pickup"])
    assert fine(client, car).json()["suggested_lesson"] is None
    assert fine(client, car, "2027-01-11T07:15:00+05:30").json()[
        "suggested_lesson"
    ]["id"] == str(lesson.pk)
    lesson.status = "cancelled_by_school"
    lesson.save(update_fields=["status"])
    assert fine(client, car, "2027-01-11T07:15:00+05:30").json()["suggested_lesson"] is None


def test_invalid_and_unauthorized_fines(api, log_in, priya, client, car, lesson, mailoutbox):
    body = {"vehicle_id": car.pk, "happened_at": "2027-01-11T07:00:00+05:30",
            "amount_paise": 100, "reason": "Signal"}
    assert api.post("/api/fines", body).json()["code"] == "NOT_LOGGED_IN"
    assert log_in(priya).post("/api/fines", body).json()["code"] == "NOT_ALLOWED"
    for key, value in (("amount_paise", 0), ("happened_at", "invalid"),
                       ("happened_at", "2027-01-11T07:00:00"), ("reason", "")):
        result = client.post("/api/fines", {**body, key: value})
        assert result.status_code == 422
        assert result.json()["field"] == key
    assert client.post("/api/fines", {**body, "vehicle_id": 999999}).status_code == 404
    assert not Fine.objects.exists()

    item = fine(client, car).json()
    path = f"/api/fines/{item['id']}/confirm"
    assert api.post(path, {"lesson_id": lesson.pk}).json()["code"] == "NOT_LOGGED_IN"
    assert log_in(priya).post(path, {"lesson_id": lesson.pk}).json()["code"] == "NOT_ALLOWED"
    for payload in ({}, {"lesson_id": lesson.pk, "responsible_note": "Someone"},
                    {"responsible_note": "  "}, {"lesson_id": 999999}):
        assert client.post(path, payload).status_code in (404, 422)
    another = Vehicle.objects.create(name="Car 8", type="car", model="Demo", registration="FINE-8")
    other_lesson = Lesson.objects.create(
        vehicle=another, person=priya.person, instructor=lesson.instructor,
        starts_at=datetime(2027, 1, 12, 9, tzinfo=IST),
        ends_at=datetime(2027, 1, 12, 9, 45, tzinfo=IST),
        kind="course", status="confirmed",
    )
    assert client.post(path, {"lesson_id": other_lesson.pk}).status_code == 404
    assert Fine.objects.get(pk=item["id"]).confirmed_at is None
    assert mailoutbox == []
