from datetime import timedelta

from django.utils import timezone

from common import clock
from finance.models import Charge
from licensing.models import RTOTest

PAYMENT_NOTICE_DAYS = 7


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
