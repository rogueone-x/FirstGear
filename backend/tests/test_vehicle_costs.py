from datetime import datetime

import pytest

from fleet.models import Breakdown, Vehicle

from .conftest import IST

pytestmark = pytest.mark.django_db


@pytest.fixture
def client(log_in, office):
    return log_in(office)


@pytest.fixture
def car(db):
    return Vehicle.objects.create(name="Car 1", type="car", model="Demo", registration="COST-1")


def test_expenses_and_breakdowns_on_vehicle_and_monthly_list(client, car, office, clock, mailoutbox):
    path = f"/api/vehicles/{car.pk}/expenses"
    for kind, amount, spent_on in (
        ("fuel", 12550, "2027-01-02"),
        ("repair", 60000, "2027-01-11"),
        ("insurance", 400000, "2026-12-30"),
        ("service", 25000, "2027-01-12"),
    ):
        response = client.post(path, {
            "kind": kind, "amount_paise": amount, "spent_on": spent_on,
        })
        assert response.status_code == 201, response.json()
        assert response.json() == {
            "id": response.json()["id"], "kind": kind,
            "amount_paise": amount, "spent_on": spent_on,
        }
    Breakdown.objects.create(
        vehicle=car, reported_by=office, reported_at=datetime(2026, 12, 20, 10, tzinfo=IST),
        note="Old fault", returned_at=datetime(2026, 12, 21, 10, tzinfo=IST),
    )
    Breakdown.objects.create(
        vehicle=car, reported_by=office, reported_at=datetime(2027, 1, 10, 11, tzinfo=IST),
        note="Won't start",
    )
    row = client.get(f"/api/vehicles/{car.pk}").json()
    assert [entry["kind"] for entry in row["expenses"]] == [
        "service", "repair", "fuel", "insurance",
    ]
    assert row["expenses"][0]["spent_on"] == "2027-01-12"
    assert row["breakdowns"][0]["note"] == "Won't start"
    assert row["breakdowns"][0]["returned_at"] is None
    assert row["breakdowns"][1]["returned_at"] == "2026-12-21T10:00:00+05:30"
    assert row["out_of_service"]
    assert row["cost_this_month_paise"] == 97550
    assert row["breakdown_count"] == 2
    assert client.get("/api/vehicles").json() == [row]
    clock.set(datetime(2027, 2, 1, 6, 15, tzinfo=IST))
    assert client.get("/api/vehicles").json()[0]["cost_this_month_paise"] == 0
    assert mailoutbox == []


@pytest.mark.parametrize("amount", [0, -1, "12.50", "abc", None])
def test_invalid_amount_identifies_field_and_does_not_record(client, car, amount, mailoutbox):
    response = client.post(f"/api/vehicles/{car.pk}/expenses", {
        "kind": "fuel", "amount_paise": amount, "spent_on": "2027-01-11",
    })
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID"
    assert response.json()["field"] == "amount_paise"
    assert not car.expenses.exists()
    assert mailoutbox == []


def test_expense_access_and_invalid_kind_or_date(api, client, car, log_in, priya):
    path = f"/api/vehicles/{car.pk}/expenses"
    payload = {"kind": "fuel", "amount_paise": 100, "spent_on": "2027-01-11"}
    assert api.post(path, payload).json()["code"] == "NOT_LOGGED_IN"
    assert log_in(priya).post(path, payload).json()["code"] == "NOT_ALLOWED"
    assert client.post("/api/vehicles/999999/expenses", payload).status_code == 404
    for key, value in (("kind", "fine"), ("spent_on", "tomorrow")):
        assert client.post(path, {**payload, key: value}).json()["field"] == key
    assert not car.expenses.exists()
