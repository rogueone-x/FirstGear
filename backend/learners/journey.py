"""Live track labels shared by Office and learners."""

from email.utils import parseaddr

from django.conf import settings
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from common import clock
from courses.models import Enrolment
from documents.services import incomplete
from finance.services import bill, bill_people, learner_bill, rupees
from learners.models import Person
from learning.practice import theory_ready
from licensing.services import licence_summary, today
from scheduling import drafts, lessons, services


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
            "next_step": home(person)["next_step"] if learner_id and row else None,
            "id": person.pk, "name": person.name, "phone": person.phone, "wants": person.wants,
            "course": row.course.name if row else None,
            "tracks": track_labels(row, dates, balance, ready, latest_test(person)),
            "licence_dates": dates, "theory_ready": theory_ready(person.pk),
        }


def step(title, detail, target):
    return {"title": title, "detail": detail, "target": target}


def next_step(row, dates, account, ready, test, drafted_lessons, next_lesson):
    if account["reminder_due_on"]:
        return step("Pay the rest before your test",
                    f"{rupees(account['balance_paise']).removesuffix('.00')} due. Pay at Office.",
                    "/learner/licence#bill")
    if test and test.result == "pending":
        detail = f"{test.test_on:%-d %B}"
        if test.lesson:
            detail += f", {timezone.localtime(test.lesson.starts_at):%-I:%M %p} · {test.lesson.vehicle.name}"
        else:
            detail += " · Ask Office for the time and vehicle."
        return step("Driving test booked", detail, "/learner/licence#tests")
    if test and test.result == "failed":
        return step("Book extra lessons", "Use any remaining included lessons first. Office will book a new test date.",
                    "/learner/lessons#book")
    if test and test.result == "passed":
        address = parseaddr(settings.DEFAULT_FROM_EMAIL)[1]
        return step("Send a review", "You passed! Review your experience or ask Office about the Refresher course.",
                    f"mailto:{address}?subject=FirstGear%20review%20and%20Refresher")
    if incomplete(row):
        return step("Finish joining", "Complete your enrolment.", "/learner/licence#joining")
    if drafted_lessons:
        title = "Your lesson is ready" if drafted_lessons == 1 else f"Your {drafted_lessons} lessons are ready"
        return step(title, "Review your schedule.", "/learner/lessons")
    if row and dates["has_licence_track"] and not dates["licence"]:
        return step("Prepare for your learner's licence test", "Take a practice test.", "/learner/progress#practice")
    if ready and dates["has_licence_track"]:
        return step("We're booking your driving test", "Check your licence dates.", "/learner/licence#tests")
    if next_lesson:
        start = timezone.localtime(next_lesson["starts_at"])
        day = "Tomorrow" if (start.date() - today()).days == 1 else f"{start:%-d %B}"
        return step("Take your next lesson", f"{day}, {start:%-I:%M %p} with {next_lesson['instructor']['name']}",
                    f"/learner/lessons#lesson-{next_lesson['id']}")
    return step("Check your lessons", "View your schedule and available times.", "/learner/lessons")


def home(person):
    now = clock.now()
    data = {**lessons.learner_home(person, now), **drafts.home_draft(person, now)}
    row = services.active_enrolment(person)
    dates, account = licence_summary(person), learner_bill(person)
    ready = bool(row and hasattr(row, "drivingreadiness"))
    test = latest_test(person)
    data["driving_test"] = test
    data["tracks"] = track_labels(row, dates, account["balance_paise"], ready, test)
    data["next_step"] = next_step(row, dates, account, ready, test, data["drafted_lessons"], data["next_lesson"])
    return data
