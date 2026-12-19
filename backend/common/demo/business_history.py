"""Repeatable October–December history for the Monday Business demo."""

from datetime import date, timedelta
from random import Random

from common.demo.monday import create, on_day
from courses.models import Enrolment
from finance.models import Charge, Payment
from fleet.models import Breakdown, VehicleExpense
from learners.models import Person
from licensing.models import RTOTest

SEED = 2027034


def seed_business_history(office, courses, vehicles):
    rng = Random(SEED)
    codes = ("two-wheeler", "car-learner", "car-licence", "refresher")
    methods = ("cash", "card", "upi")
    # Three completed calendar months preceding the Monday scene. Dates are tied to
    # the snapshot, never the machine clock, and generated in a stable order.
    for month in (10, 11, 12):
        for index in range(8):
            day = date(2026, month, 2 + index * 3)
            when = on_day("11:00", day)
            code = codes[(index + month) % len(codes)]
            course = courses[code]
            person = create(
                Person, created_at=when,
                name=f"Demo History {month}-{index + 1}",
                phone=f"+910001{month:02}{index:04}",
                email=f"history-{month}-{index + 1}@example.invalid",
                source="walk_in", wants=course.vehicle_type,
            )
            # Every month has an enquiry that never enrolled or paid.
            if index == 7:
                continue
            price = course.price_paise
            create(
                Enrolment, created_at=when, person=person, course=course,
                price_paise=price, included_lessons=1 if course.is_refresher else course.included_lessons,
            )
            create(
                Payment, created_at=when, received_at=when, person=person,
                received_by=office, method=methods[(index + month) % 3],
                amount_paise=price if index % 3 else price // 2,
            )
            if index == 0:
                create(Charge, created_at=when, person=person,
                       kind=Charge.Kind.EXTRA_LESSON, description="Extra lesson",
                       amount_paise=90_000 + rng.randrange(3) * 10_000)
            if index == 1:
                create(Charge, created_at=when, person=person,
                       kind=Charge.Kind.LICENCE_SERVICE, description="Licence service",
                       amount_paise=30_000 + rng.randrange(3) * 10_000)
            if index == 2:
                create(Charge, created_at=when, person=person,
                       kind=Charge.Kind.GOVERNMENT_FEE, description="RTO fee",
                       amount_paise=20_000 + rng.randrange(3) * 10_000)
            if index in (3, 4):
                create(RTOTest, created_at=when, person=person, kind="driving",
                       test_on=day, result="passed" if index == 3 else "failed")
        for number in range(2):
            when = on_day("14:00", date(2026, month, 4 + number * 7))
            create(VehicleExpense, vehicle=vehicles["Car 7"], created_at=when,
                   spent_on=when.date(), kind="repair", amount_paise=60000 + number * 20000)
            if number == 0:
                create(VehicleExpense, vehicle=vehicles["Car 1"], created_at=when,
                       spent_on=when.date(), kind="fuel", amount_paise=50000)
            create(
                Breakdown, created_at=when, vehicle=vehicles["Car 7"],
                reported_by=office, reported_at=when, returned_at=when + timedelta(hours=2),
                note="Historic repair",
            )
