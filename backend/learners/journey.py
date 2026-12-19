"""Live track labels shared by Office and learners."""

from django.db.models import Exists, OuterRef, Q

from courses.models import Enrolment
from finance.services import bill, bill_people, rupees
from learners.models import Person
from learning.practice import theory_ready
from licensing.services import licence_summary, today


def matching(q):
    people = Person.objects.order_by("name", "pk")
    if q:
        match = Q(name__icontains=q)
        digits = "".join(c for c in q if c.isdigit())
        if digits and not any(c.isalpha() for c in q):
            match |= Q(phone__contains=digits)
        people = people.filter(match)
    return people


def search(q):
    return matching(q).annotate(enrolled=Exists(Enrolment.objects.filter(person_id=OuterRef("pk"))))


def track_labels(row, dates, balance, ready, test):
    if not row:
        return {"training": "Enquiry", "licence": "Not enrolled", "payment": "Not enrolled"}
    number = row.next_lesson_number
    training = f"Lesson {number} of {row.included_lessons}" if number else "Lessons complete"
    licence = "Waiting for learner’s licence"
    opens = dates["earliest_driving_test_on"]
    if not dates["has_licence_track"]:
        licence = "Full licence"
    elif test and test.result != "pending":
        licence = f"Driving test {test.result}"
    elif dates["expiry_warning"] == "expired":
        licence = "Learner’s licence expired"
    elif opens and opens > today():
        licence = f"Driving test opens {opens:%-d %B}"
    elif test:
        licence = f"Driving test on {test.test_on:%-d %B}"
    elif opens:
        licence = "Driving test open"
    payment = "Paid in full"
    if balance > 0:
        payment = rupees(balance).removesuffix(".00") + (
            " due before your test" if dates["has_licence_track"] else " due"
        )
    return {"training": "Test-Ready" if ready else training, "licence": licence, "payment": payment}


def latest_test(person):
    return person.rto_tests.filter(kind="driving").select_related(
        "lesson__vehicle", "lesson__instructor"
    ).order_by("-attempt", "-pk").first()


def directory(q="", filter_by="", learner_id=None):
    people = matching(q)
    if learner_id:
        people = people.filter(pk=learner_id)
    for person in bill_people(people).prefetch_related("enrolments__drivingreadiness"):
        row = max(person.enrolments.all(), key=lambda r: (r.completed_at is None, r.created_at, r.pk),
                  default=None)
        dates = licence_summary(person)
        ready = bool(row and not row.completed_at and hasattr(row, "drivingreadiness"))
        balance = bill(person)["balance_paise"]
        filters = {
            "enquiries": row is None,
            "waiting_for_licence": row and dates["has_licence_track"] and not dates["road_lessons_bookable"],
            "ready_for_test": ready,
            "owes_money": balance > 0,
        }
        if filter_by and not filters[filter_by]:
            continue
        yield {
            "id": person.pk, "name": person.name, "phone": person.phone,
            "course": row.course.name if row else None,
            "tracks": track_labels(row, dates, balance, ready, latest_test(person)),
            "licence_dates": dates, "theory_ready": theory_ready(person.pk),
        }
