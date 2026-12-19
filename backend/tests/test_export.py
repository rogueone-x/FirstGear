import csv
from io import StringIO

from .test_instructor_today import lesson_factory  # noqa: F401


def test_export(api, office, priya, suresh, log_in, clock, lesson_factory, mailoutbox):  # noqa: F811
    url = "/api/business/export"
    assert api.get(url).status_code == 401
    for user in (priya, suresh):
        assert log_in(user).get(url).status_code == 403
    client = log_in(office)
    assert client.get(url, {"period": "year"}).status_code == 422
    suresh.instructor.hourly_rate_paise = 10000
    suresh.instructor.save()
    lesson = lesson_factory(suresh.instructor, status="completed")
    lesson.person.name = "=A1, Test"
    lesson.person.save()
    clock.advance(days=1)
    for period, minutes in (("today", 0), ("week", 45), ("month", 45)):
        result = client.get(url, {"period": period})
        assert result["Content-Type"].startswith("text/csv")
        screen = client.get("/api/business", {"period": period}).json()
        assert screen["instructors"] == [{"name": "Suresh", "minutes": minutes,
                                         "pay_paise": 7500 if minutes else 0}]
        rows = list(csv.DictReader(StringIO(result.content.decode("utf-8-sig"))))
        assert all(row["From (IST)"] == screen["from_date"] for row in rows)
        pay = next(row for row in rows if row["Section"] == "Teaching pay")
        assert int(pay["Minutes"]) == minutes
        assert pay["INR"] == ("75.00" if minutes else "0.00")
        assert rows[-1]["Name"] == "'=A1, Test" and rows[-1]["INR"] == "7500.00"
        if minutes:
            assert next(row for row in rows if row["Name"] == "Car")["INR"] == "7500.00"
    assert not mailoutbox
