from datetime import date

from finance.models import Payment
from learners.models import Person
from learning.models import DrivingReadiness
from licensing.models import Licence

from .test_slots import enrol


def test_directory(office, priya, rohan, suresh, log_in, clock):
    client = log_in(office)
    for user in (suresh, priya):
        assert log_in(user).get("/api/search?q=Pri").status_code == 403
    row = enrol(priya.person)
    row.price_paise = 1050000
    row.save()
    Payment.objects.create(person=priya.person, amount_paise=525000, received_by=office, method="cash")
    Licence.objects.filter(person=priya.person).update(issued_on=date(2026, 12, 18))
    DrivingReadiness.objects.create(enrolment=row, instructor=suresh.instructor, confirmed_at=clock.now())
    waiting = Person.objects.create(name="Neha", phone="+919123456789")
    enrol(waiting, code="second")
    Licence.objects.filter(person=waiting).delete()
    for q in ("RiY", "000 012"):
        (hit,) = client.get("/api/search", {"q": q}).json()
        assert hit["enrolled"] and hit["name"] == "Priya"
    assert not client.get("/api/search?q=Roh").json()[0]["enrolled"]
    assert client.get("/api/search?q=Nobody").json() == []
    for key, names in [("enquiries", ["Rohan"]), ("waiting_for_licence", ["Neha"]),
                       ("ready_for_test", ["Priya"]), ("owes_money", ["Neha", "Priya"])]:
        rows = client.get("/api/learners", {"filter": key}).json()
        assert [r["name"] for r in rows] == names
    (hit,) = client.get("/api/learners?q=priy").json()
    assert hit["course"] == row.course.name
    assert hit["tracks"] == {"training": "Test-Ready", "licence": "Driving test opens 17 January",
                             "payment": "₹5,250 due before your test"}
    assert client.get("/api/learners?filter=wrong").status_code == 422
