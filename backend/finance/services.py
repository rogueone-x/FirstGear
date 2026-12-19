from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Count, Q, Sum
from django.utils import timezone

from common import clock
from courses.models import Enrolment
from finance.models import Charge, Payment
from fleet.models import Breakdown, Vehicle, VehicleExpense
from instructors.services import period_pay
from learners.models import Person
from licensing.models import RTOTest

PAYMENT_NOTICE_DAYS = 7


def joining_payment(enrolment, method, office):
    Payment.objects.create(person=enrolment.person, amount_paise=enrolment.price_paise // 2,
                           method=method, received_by=office)


def gst(amount_paise):
    # This fraction cannot be exactly half a paise. Keep the calculation in integers.
    return (amount_paise * 18 + 59) // 118


def rupees(paise):
    whole, fraction = divmod(paise, 100)
    return f"₹{whole:,}.{fraction:02d}"


def pending_payment_tests(today):
    return RTOTest.objects.filter(
        kind="driving", result="pending", test_on__range=(today, today + timedelta(days=PAYMENT_NOTICE_DAYS)),
    ).order_by("test_on", "pk")


def bill_people(people):
    return people.prefetch_related("enrolments__course", "charges", "payments")


def bill(person, *, reminder_test=None):
    school, government = [], []
    for row in sorted(person.enrolments.all(), key=lambda row: (row.created_at, row.pk)):
        school.append({"description": row.course.name, "amount_paise": row.price_paise,
                       "gst_paise": gst(row.price_paise)})
    for row in sorted(person.charges.all(), key=lambda row: (row.created_at, row.pk)):
        is_government = row.kind == Charge.Kind.GOVERNMENT_FEE
        (government if is_government else school).append({
            "description": row.description, "amount_paise": row.amount_paise,
            "gst_paise": 0 if is_government else gst(row.amount_paise),
        })
    payments = sorted(person.payments.all(), key=lambda row: (row.received_at, row.pk))
    total = sum(row["amount_paise"] for row in school + government)
    paid = sum(row.amount_paise for row in payments)
    return {
        "learner": person.name, "school_charges": school, "government_fees": government,
        "payments": payments, "total_paise": total, "paid_paise": paid,
        "balance_paise": total - paid,
        "reminder_due_on": reminder_test.test_on if reminder_test and total > paid else None,
    }


def learner_bill(person):
    today = timezone.localtime(clock.now()).date()
    test = pending_payment_tests(today).filter(person=person).first()
    return bill(person, reminder_test=test)


IST = ZoneInfo("Asia/Kolkata")


def ratio(count, total):
    return {"count": count, "total": total, "percent": round(count * 100 / total, 1) if total else None}


def outcomes(start, now):
    days = start.date(), now.astimezone(IST).date()
    expenses = VehicleExpense.objects.filter(spent_on__range=days, created_at__lte=now)
    incidents = Breakdown.objects.filter(reported_at__range=(start, now))
    costs = dict(expenses.values_list("vehicle_id").annotate(Sum("amount_paise")))
    counts = dict(incidents.values_list("vehicle_id").annotate(Count("pk")))
    tests = RTOTest.objects.filter(kind="driving", attempt=1, result__in=["passed", "failed"],
                                   test_on__range=days, created_at__lte=now)
    results = tests.aggregate(passed=Count("pk", filter=Q(result="passed")), total=Count("pk"))
    enquiries = Person.objects.filter(created_at__range=(start, now))
    converted = enquiries.filter(enrolments__created_at__lte=now).distinct().count()
    return {
        "vehicles": [
            {"name": name, "cost_paise": costs.get(pk, 0), "breakdowns": counts.get(pk, 0)}
            for pk, name in Vehicle.objects.order_by("name", "pk").values_list("pk", "name")
        ],
        "first_try": ratio(results["passed"], results["total"]),
        "conversion": ratio(converted, enquiries.count()),
    }


def business(period):
    """School charges by source, all unallocated receipts by method, and live dues."""
    now = clock.now()
    today = timezone.localtime(now, IST).date()
    first = {
        "today": today,
        "week": today - timedelta(days=today.weekday()),
        "month": today.replace(day=1),
    }[period]
    # Half-open local time window; do not include events later than the fake clock.
    start = datetime.combine(first, time.min, IST)
    enrolments = Enrolment.objects.filter(created_at__gte=start, created_at__lte=now)
    charges = Charge.objects.filter(created_at__gte=start, created_at__lte=now)
    payments = Payment.objects.filter(received_at__gte=start, received_at__lte=now)

    course_rows = list(enrolments.exclude(course__code="refresher").values(
        "course__code", "course__name"
    ).annotate(amount=Sum("price_paise")).order_by("course__name", "course__code"))
    courses = [
        {"code": row["course__code"], "name": row["course__name"], "amount_paise": row["amount"]}
        for row in course_rows
    ]
    enrolment_total = enrolments.aggregate(total=Sum("price_paise"))["total"] or 0
    by_kind = dict(charges.values("kind").annotate(total=Sum("amount_paise")).values_list("kind", "total"))
    by_method = {"cash": 0, "card": 0, "upi": 0}
    by_method.update(dict(payments.values("method").annotate(total=Sum("amount_paise")).values_list("method", "total")))

    # Dues are as of the clock, independent of the selected reporting period.
    balances = {}
    people = dict(Person.objects.filter(enrolments__created_at__lte=now).distinct().values_list("pk", "name"))
    for person_id, amount in Enrolment.objects.filter(
        person_id__in=people, created_at__lte=now
    ).values_list("person_id", "price_paise"):
        balances[person_id] = balances.get(person_id, 0) + amount
    for person_id, amount in Charge.objects.filter(
        person_id__in=people, created_at__lte=now
    ).values_list("person_id", "amount_paise"):
        balances[person_id] = balances.get(person_id, 0) + amount
    for person_id, amount in Payment.objects.filter(
        person_id__in=people, received_at__lte=now
    ).values_list("person_id", "amount_paise"):
        balances[person_id] = balances.get(person_id, 0) - amount
    dues = [
        {"learner_id": pk, "learner": people[pk], "balance_paise": balance}
        for pk, balance in balances.items() if balance > 0
    ]
    dues.sort(key=lambda row: (-row["balance_paise"], row["learner"], row["learner_id"]))

    return {
        "period": period, "from_date": first, "to_date": today,
        "has_data": enrolments.exists() or charges.exists() or payments.exists(),
        "courses": courses,
        "extra_lessons_paise": by_kind.get(Charge.Kind.EXTRA_LESSON, 0),
        "licence_services_paise": by_kind.get(Charge.Kind.LICENCE_SERVICE, 0),
        "refresher_lessons_paise": enrolment_total - sum(row["amount_paise"] for row in courses),
        "school_charges_paise": enrolment_total + by_kind.get(Charge.Kind.EXTRA_LESSON, 0)
        + by_kind.get(Charge.Kind.LICENCE_SERVICE, 0),
        "government_fees_paise": by_kind.get(Charge.Kind.GOVERNMENT_FEE, 0),
        "receipts_by_method_paise": by_method,
        "receipts_paise": sum(by_method.values()),
        "dues": dues,
        "instructors": list(period_pay(start, now)),
        **outcomes(start, now),
    }
