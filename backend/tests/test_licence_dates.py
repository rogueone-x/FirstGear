from datetime import datetime

import pytest


def test_office_records_licence_and_learner_reads_calculated_dates(office, priya, log_in):
    path = f"/api/learners/{priya.person_id}"
    response = log_in(office).post(
        f"{path}/licences", {"number": "KL-123", "issued_on": "2026-12-18"}
    )
    assert response.status_code == 201
    data = log_in(priya).get(f"{path}/licence").json()
    assert data["licence"]["issued_on"] == "2026-12-18"
    assert data["licence"]["expires_on"] == "2027-06-18"
    assert data["earliest_driving_test_on"] == "2027-01-17"
    assert data["road_lessons_bookable"] is True
    assert data["driving_test_eligible"] is False
    assert data["has_licence_track"] is True


@pytest.mark.parametrize(
    "day,eligible,bookable,warning",
    [
        ("2027-01-16", False, True, None),
        ("2027-01-17", True, True, None),
        ("2027-06-18", True, True, "expiring"),
        ("2027-06-19", False, False, "expired"),
    ],
)
def test_wait_and_expiry_boundaries(day, eligible, bookable, warning, office, priya, log_in, clock):
    path = f"/api/learners/{priya.person_id}"
    log_in(office).post(f"{path}/licences", {"number": "KL-123", "issued_on": "2026-12-18"})
    clock.set(datetime.fromisoformat(f"{day}T00:00:00+05:30"))
    data = log_in(priya).get(f"{path}/licence").json()
    assert data["driving_test_eligible"] is eligible
    assert data["road_lessons_bookable"] is bookable
    assert data["expiry_warning"] == warning


@pytest.mark.parametrize(
    "issued,expires",
    [("2026-08-31", "2027-02-28"), ("2023-08-31", "2024-02-29"), ("2026-03-31", "2026-09-30")],
)
def test_six_calendar_months_clamps_month_ends(issued, expires, office, priya, log_in):
    response = log_in(office).post(
        f"/api/learners/{priya.person_id}/licences", {"number": "KL-123", "issued_on": issued}
    )
    assert response.status_code == 201
    assert response.json()["expires_on"] == expires


def test_office_list_shows_upcoming_expiry(office, priya, log_in):
    client = log_in(office)
    client.post(
        f"/api/learners/{priya.person_id}/licences",
        {"number": "KL-123", "issued_on": "2026-08-06"},
    )
    response = client.get("/api/learners")
    assert response.status_code == 200
    row = response.json()[0]
    assert row["id"] == str(priya.person_id)
    assert row["licence_dates"]["expiry_warning"] == "expiring"
    assert row["licence_dates"]["days_until_expiry"] == 26


def test_without_licence_road_lessons_are_blocked(priya, log_in):
    data = log_in(priya).get(f"/api/learners/{priya.person_id}/licence").json()
    assert data["licence"] is None
    assert data["road_lessons_bookable"] is False
    assert data["driving_test_eligible"] is False
    assert data["earliest_driving_test_on"] is None


@pytest.mark.parametrize("body,field", [
    ({"issued_on": "2027-01-12"}, "issued_on"),
    ({"issued_on": "not-a-date"}, "issued_on"),
    ({"issued_on": "2026-12-18", "expires_on": "2027-06-19"}, "expires_on"),
    ({"issued_on": "2026-12-18", "kind": "full"}, "expires_on"),
    ({"issued_on": "2026-12-18", "number": " "}, "number"),
])
def test_invalid_dates_are_rejected(body, field, office, priya, log_in):
    response = log_in(office).post(
        f"/api/learners/{priya.person_id}/licences", {"number": "KL-123", **body}
    )
    assert response.status_code == 422
    assert response.json()["field"] == field


def test_office_can_correct_dates_without_duplicate_records(office, priya, log_in):
    path = f"/api/learners/{priya.person_id}"
    client = log_in(office)
    first = client.post(f"{path}/licences", {"number": "KL-123", "issued_on": "2026-12-18"})
    corrected = client.post(f"{path}/licences", {"number": "KL-124", "issued_on": "2026-12-19"})
    assert corrected.status_code == 200
    assert corrected.json()["id"] == first.json()["id"]
    data = log_in(priya).get(f"{path}/licence").json()
    assert data["earliest_driving_test_on"] == "2027-01-18"
    assert data["licence"]["expires_on"] == "2027-06-19"


def test_licence_access_is_role_and_owner_scoped(office, priya, rohan, suresh, log_in, api):
    path = f"/api/learners/{priya.person_id}"
    body = {"number": "KL-123", "issued_on": "2026-12-18"}
    assert api.get(f"{path}/licence").status_code == 401
    assert api.post(f"{path}/licences", body).status_code == 401
    for user in (rohan, suresh):
        assert log_in(user).get(f"{path}/licence").status_code == 403
    for user in (priya, rohan, suresh):
        client = log_in(user)
        assert client.post(f"{path}/licences", body).status_code == 403
        assert client.get("/api/learners").status_code == 403
    assert log_in(office).get("/api/learners/999999/licence").status_code == 404


def test_refresher_uses_full_licence_without_licence_track(office, priya, log_in):
    from courses.models import Course, Enrolment

    course = Course.objects.create(
        code="refresher", name="Refresher", price_paise=70000,
        lesson_minutes=60, vehicle_type="car",
    )
    Enrolment.objects.create(person=priya.person, course=course, price_paise=70000, included_lessons=1)
    path = f"/api/learners/{priya.person_id}"
    client = log_in(office)
    assert client.post(f"{path}/licences", {
        "number": "KL-123", "issued_on": "2026-12-18"
    }).status_code == 422
    assert client.post(f"{path}/licences", {
        "kind": "full", "number": "KL-FULL", "issued_on": "2026-12-18", "expires_on": "2036-12-18"
    }).status_code == 201
    data = log_in(priya).get(f"{path}/licence").json()
    assert data["has_licence_track"] is False
    assert data["earliest_driving_test_on"] is None
    assert data["driving_test_eligible"] is False
    assert data["road_lessons_bookable"] is True
