from datetime import timedelta

import pytest

from licensing.models import RTOTest

from .test_booking import free_times, selection
from .test_slots import add_instructor, add_vehicle, enrol


def test_bill_uses_enrolment_price_and_separates_gst_and_government_fees(priya, office, log_in):
    enrolment = enrol(priya.person)
    enrolment.price_paise = 750_000
    enrolment.save(update_fields=["price_paise"])
    client = log_in(office)
    path = f"/api/learners/{priya.person_id}"
    assert client.post(f"{path}/charges", {
        "amount_paise": 50_000, "kind": "government_fee", "description": "RTO fee",
    }, format="json").status_code == 201
    assert client.post(f"{path}/charges", {
        "amount_paise": 11_800, "kind": "licence_service", "description": "Application help",
    }, format="json").status_code == 201
    for method in ("cash", "card", "upi"):
        result = client.post(f"{path}/payments", {"amount_paise": 125_000, "method": method}, format="json")
        assert result.status_code == 201

    response = log_in(priya).get(f"{path}/bill")
    assert response.status_code == 200
    bill = response.json()
    course, service = bill["school_charges"]
    assert (course["amount_paise"] - course["gst_paise"], course["gst_paise"]) == (635_593, 114_407)
    assert service["gst_paise"] == 1800
    assert bill["government_fees"] == [{"description": "RTO fee", "amount_paise": 50_000, "gst_paise": 0}]
    assert {row["method"] for row in bill["payments"]} == {"cash", "card", "upi"}
    assert bill["paid_paise"] == 375_000
    assert bill["balance_paise"] == 436_800


def test_bill_is_private_and_positive_balance_does_not_block_booking(priya, rohan, log_in):
    enrol(priya.person)
    add_vehicle()
    add_instructor()
    path = f"/api/learners/{priya.person_id}"
    learner = log_in(priya)
    assert learner.get(f"{path}/bill").json()["balance_paise"] > 0
    assert log_in(rohan).get(f"{path}/bill").status_code == 403
    for endpoint in ("charges", "payments", "payment-reminder"):
        assert learner.post(f"{path}/{endpoint}").status_code == 403
    (option,) = free_times(learner, priya)
    assert learner.post("/api/lessons", selection(priya, option), format="json").status_code == 201


@pytest.mark.parametrize("amount", [0, -1, "100.5", True])
def test_invalid_payment_amount_is_rejected(amount, priya, office, log_in):
    response = log_in(office).post(f"/api/learners/{priya.person_id}/payments", {
        "amount_paise": amount, "method": "cash",
    }, format="json")
    assert response.status_code == 422
    assert response.json()["field"] == "amount_paise"


def test_attention_opens_at_seven_days_and_office_can_email_until_paid(priya, office, log_in, clock, mailoutbox):
    enrolment = enrol(priya.person)
    priya.person.email = "learner@example.test"
    priya.person.save(update_fields=["email"])
    RTOTest.objects.create(person=priya.person, kind="driving", test_on=clock.now().date() + timedelta(days=8))
    client = log_in(office)
    path = f"/api/learners/{priya.person_id}"
    key = f"unpaid-balance:{priya.person_id}"

    def attention():
        return [item for item in client.get("/api/attention").json() if item["key"] == key]

    assert not attention()
    assert client.post(f"{path}/payment-reminder").status_code == 422
    clock.advance(days=1)
    (item,) = attention()
    assert item["action"]["target"] == f"/office/learners/{priya.person_id}/bill"
    assert client.post(f"{path}/payment-reminder").status_code == 204
    assert [message.to for message in mailoutbox] == [[priya.person.email]]
    assert client.post(f"{path}/payments", {"amount_paise": enrolment.price_paise, "method": "upi"}).status_code == 201
    assert not attention()
    assert client.post(f"{path}/payment-reminder").status_code == 422
