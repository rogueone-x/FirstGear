"""Business figures through the Office HTTP API, against the repeatable demo."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from django.core.management import call_command

from courses.models import Course, Enrolment
from finance.models import Charge, Payment
from learners.models import Person

IST = ZoneInfo("Asia/Kolkata")


def test_seed_outcomes(demo_office, mailoutbox):
    client = demo_office
    loaded = client.post("/api/demo/load", {"snapshot": "monday"}).json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {loaded['token']}")
    for month in (10, 11, 12):
        client.post("/api/demo/clock", {"now": f"2026-{month}-28T23:59:00+05:30"})
        data = client.get("/api/business?period=month").json()
        assert data["conversion"] == {"count": 7, "total": 8, "percent": 87.5}
        assert data["first_try"] == {"count": 1, "total": 2, "percent": 50}
        assert len(data["vehicles"]) == 18
        assert {v["name"]: (v["cost_paise"], v["breakdowns"]) for v in data["vehicles"]
                if v["cost_paise"] or v["breakdowns"]} == {"Car 1": (50000, 0), "Car 7": (140000, 2)}
    client.post("/api/demo/clock", {"now": "2026-12-11T13:59:00+05:30"})
    for period, total in (("today", 1), ("week", 2)):
        data = client.get("/api/business", {"period": period}).json()
        assert data["conversion"] == {"count": total, "total": total, "percent": 100}
        assert data["first_try"] == {"count": 1, "total": 1, "percent": 100}
        assert not any(row["breakdowns"] or row["cost_paise"] for row in data["vehicles"])
    assert not mailoutbox


def test_result_filter_and_conversion_date(office, log_in, clock, priya):
    from licensing.models import RTOTest

    clock.advance(days=1)
    person = priya.person
    course = Course.objects.create(code="car", price_paise=100, lesson_minutes=45)
    person.enrolments.create(course=course, included_lessons=1, price_paise=100)
    for kind, attempt, result in [("learners", 1, "passed"), ("driving", 2, "passed"),
                                  ("driving", 1, "pending"), ("driving", 1, "failed")]:
        RTOTest.objects.create(person=person, kind=kind, attempt=attempt, result=result,
                               test_on=clock.now().date())
    client = log_in(office)
    data = client.get("/api/business?period=today").json()
    assert data["first_try"] == {"count": 0, "total": 1, "percent": 0}
    assert data["conversion"] == {"count": 0, "total": 0, "percent": None}
    assert client.get("/api/business?period=week").json()["conversion"]["count"] == 1


@pytest.fixture
def demo_office(api, transactional_db):
    call_command("create_demo_logins")
    login = api.post("/api/login", {"email": "office@example.com", "password": "firstgear-demo"})
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {login.json()['token']}")
    return api


@pytest.mark.django_db
def test_october_hand_count_from_seed_and_repeated_load(demo_office, mailoutbox):
    client = demo_office
    expected = None
    for _ in range(2):
        response = client.post("/api/demo/load", {"snapshot": "monday"})
        assert response.status_code == 200, response.json()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['token']}")
        assert client.post("/api/demo/clock", {"now": "2026-10-31T23:59:00+05:30"}).status_code == 200
        result = client.get("/api/business?period=month")
        assert result.status_code == 200, result.json()
        data = result.json()
        assert (data["from_date"], data["to_date"]) == ("2026-10-01", "2026-10-31")
        # Seven enrolled people: 2 car + licence, 2 two-wheeler, 1 car
        # learner, 2 refresher; the eighth is only an enquiry.
        assert {row["code"]: row["amount_paise"] for row in data["courses"]} == {
            "car-licence": 2_100_000, "two-wheeler": 700_000, "car-learner": 750_000,
        }
        assert data["refresher_lessons_paise"] == 140_000
        assert data["extra_lessons_paise"] == 110_000
        assert data["licence_services_paise"] == 50_000
        assert data["school_charges_paise"] == 3_850_000
        assert data["government_fees_paise"] == 30_000
        # Receipts are independent of charges: part payments and all methods.
        assert data["receipts_by_method_paise"] == {
            "cash": 420_000, "card": 1_075_000, "upi": 1_120_000,
        }
        assert data["receipts_paise"] == 2_615_000
        assert sum(row["balance_paise"] for row in data["dues"]) == 1_265_000
        assert len(data["dues"]) == 5
        assert data["has_data"] is True
        if expected:
            assert {key: value for key, value in data.items() if key != "dues"} == expected
        expected = {key: value for key, value in data.items() if key != "dues"}
    assert not mailoutbox


@pytest.mark.django_db
def test_three_months_and_monday_periods_have_hand_counted_figures(demo_office, mailoutbox):
    client = demo_office
    loaded = client.post("/api/demo/load", {"snapshot": "monday"}).json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {loaded['token']}")
    for month, courses, refresher, extra, licence, government, methods, dues in (
        (10, (750_000, 2_100_000, 700_000), 140_000, 110_000, 50_000,
         30_000, (420_000, 1_075_000, 1_120_000), 1_265_000),
        (11, (1_500_000, 1_050_000, 700_000), 140_000, 110_000, 40_000,
         30_000, (420_000, 1_100_000, 935_000), 2_380_000),
        (12, (1_500_000, 2_100_000, 700_000), 70_000, 100_000, 40_000,
         40_000, (735_000, 1_100_000, 1_800_000), 3_295_000),
    ):
        client.post("/api/demo/clock", {"now": f"2026-{month:02}-28T23:59:00+05:30"})
        data = client.get("/api/business?period=month").json()
        assert tuple(next(row["amount_paise"] for row in data["courses"] if row["code"] == code)
                     for code in ("car-learner", "car-licence", "two-wheeler")) == courses
        assert data["refresher_lessons_paise"] == refresher
        assert data["extra_lessons_paise"] == extra
        assert data["licence_services_paise"] == licence
        assert data["school_charges_paise"] == sum(courses) + refresher + extra + licence
        assert data["government_fees_paise"] == government
        assert tuple(data["receipts_by_method_paise"][key] for key in ("cash", "card", "upi")) == methods
        assert sum(row["balance_paise"] for row in data["dues"]) == dues

    client.post("/api/demo/clock", {"now": "2027-01-11T06:15:00+05:30"})
    for period, start in (
        ("today", "2027-01-11"), ("week", "2027-01-11"), ("month", "2027-01-01"),
    ):
        data = client.get("/api/business", {"period": period}).json()
        assert (data["from_date"], data["to_date"]) == (start, "2027-01-11")
        # 28 Car Learner, 1 Car + Licence, 8 Two-Wheeler at the scene start.
        assert data["school_charges_paise"] == 24_850_000
        assert {row["code"]: row["amount_paise"] for row in data["courses"]} == {
            "car-learner": 21_000_000, "car-licence": 1_050_000, "two-wheeler": 2_800_000,
        }
        assert data["refresher_lessons_paise"] == 0
        assert data["extra_lessons_paise"] == 0
        assert data["licence_services_paise"] == 0
        assert data["receipts_by_method_paise"] == {"cash": 0, "card": 0, "upi": 1_650_000}
        assert data["government_fees_paise"] == 0
        assert sum(row["balance_paise"] for row in data["dues"]) == 26_495_000
    assert not mailoutbox


@pytest.mark.django_db
def test_empty_business_and_access(api, office, priya, suresh, log_in, mailoutbox):
    assert api.get("/api/business").json()["code"] == "NOT_LOGGED_IN"
    assert log_in(priya).get("/api/business").json()["code"] == "NOT_ALLOWED"
    assert log_in(suresh).get("/api/business").json()["code"] == "NOT_ALLOWED"
    client = log_in(office)
    data = client.get("/api/business").json()
    assert data["has_data"] is False
    assert data["dues"] == []
    assert data["courses"] == []
    assert client.get("/api/business?period=year").json() == {
        "code": "INVALID", "message": "Choose today, week or month.",
        "field": "period", "options": [],
    }
    assert not mailoutbox


@pytest.mark.django_db
def test_local_week_month_and_live_dues(clock, office, log_in, mailoutbox):
    client = log_in(office)
    clock.set(datetime(2027, 1, 10, 23, 55, tzinfo=IST))  # Sunday
    person = Person.objects.create(name="Week Learner", phone="+919800004321")
    course = Course.objects.create(code="car-learner", name="Car Learner", price_paise=750_000,
                                   included_lessons=20, lesson_minutes=45, vehicle_type="car")
    Enrolment.objects.create(person=person, course=course, price_paise=750_000, included_lessons=20)
    Charge.objects.create(person=person, kind="government_fee", description="RTO", amount_paise=20_000)
    Payment.objects.create(person=person, received_by=office, method="cash", amount_paise=100_000)
    sunday = client.get("/api/business?period=week").json()
    assert sunday["from_date"] == "2027-01-04"
    assert sunday["school_charges_paise"] == 750_000
    assert sunday["government_fees_paise"] == 20_000
    assert sunday["receipts_by_method_paise"]["cash"] == 100_000
    assert sunday["dues"][0]["balance_paise"] == 670_000
    clock.set(datetime(2027, 1, 11, 0, 5, tzinfo=IST))  # Monday, same month
    monday = client.get("/api/business?period=week").json()
    assert monday["from_date"] == "2027-01-11"
    assert monday["has_data"] is False
    assert monday["dues"][0]["balance_paise"] == 670_000
    assert client.get("/api/business?period=month").json()["school_charges_paise"] == 750_000
    assert not mailoutbox
