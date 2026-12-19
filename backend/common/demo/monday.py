"""The shared school baseline and the Monday scene before Car 7 is reported."""

from datetime import date, datetime, time, timedelta
from itertools import batched
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import connection, transaction

from accounts.management.commands.create_demo_logins import PASSWORD
from accounts.models import Role, User
from common.models import VehicleType
from courses.models import Course, Enrolment
from finance.models import Payment
from fleet.models import Breakdown, Vehicle, VehicleDueDate
from instructors.models import Instructor, Leave, Shift
from learners.models import Availability, Person
from learning.catalog import initial_skills
from learning.models import Level, Question, Skill, SkillRating
from learning.questions import seed_questions
from licensing.models import Licence, RTOTest
from scheduling.models import Lesson, LessonKind, LessonStatus

IST = ZoneInfo("Asia/Kolkata")
DAY = date(2027, 1, 11)
MONDAY = datetime.combine(DAY, time(6, 15), IST)
START = datetime(2026, 12, 21, 10, tzinfo=IST)

MORNING = ("Suresh", "Anil", "Deepa", "Farhan", "Ganesh")
EVENING = ("Meera", "Sunil", "Lakshmi", "Pooja")
WOMEN = {"Deepa", "Meera", "Lakshmi", "Pooja"}
SCOOTER_INSTRUCTORS = {"Ganesh", "Pooja"}

# The background lessons occupy the same slots as on the prototype day board.
BOARD = (
    ("Anil", "Car 1", 45, "Isha 07:30 Nikhil 08:30 Tara 09:30 Om 11:00"),
    ("Deepa", "Car 2", 45, "Sana 06:15 Ritu 07:15 Asha 08:30 Divya 10:00"),
    ("Farhan", "Car 5", 45, "Kabir 06:30 Yash 07:30 Manoj 08:30 Zoya 10:30"),
    ("Ganesh", "Scooter 1", 30, "Aman 06:30 Jay 07:00 Ved 07:30 Leena 08:15 Sid 09:00"),
    ("Meera", "Car 4", 45, "Gauri 15:00 Hema 18:15"),
    ("Sunil", "Car 6", 45, "Raj 14:00 Uma 16:30 Neil 17:30 Dev 18:30"),
    ("Lakshmi", "Car 8", 45, "Pallavi 13:00 Mira 16:00 Jaya 17:15 Ila 18:30"),
    ("Pooja", "Scooter 2", 30, "Tej 16:30 Bina 17:15 Arya 18:00"),
)
CAR_7 = (
    ("Rohan", "Suresh", "06:15", 45),
    ("Priya", "Suresh", "07:15", 45),
    ("Neha", "Suresh", "08:30", 45),
    ("Arjun", "Suresh", "11:00", 60),
    ("Kavya", "Meera", "17:00", 45),
)

OFFICE_EMAIL = "office@example.com"
LEARNER_EMAIL = "learner@example.com"
INSTRUCTOR_EMAIL = "instructor@example.com"
BOOTSTRAP_EMAILS = {OFFICE_EMAIL, LEARNER_EMAIL, INSTRUCTOR_EMAIL}


def person_email(name):
    return f"{name.lower()}@example.invalid"


def seed_email(name, role):
    if name == "Priya" and role == Role.LEARNER:
        return LEARNER_EMAIL
    if name == "Suresh" and role == Role.INSTRUCTOR:
        return INSTRUCTOR_EMAIL
    return person_email(name)


LEARNER_NAMES = (
    *(row[0] for row in CAR_7),
    *(name for _, _, _, slots in BOARD for name in slots.split()[::2]),
    "Kiran",
    "Harsh",
)
SEEDED_EMAILS = {
    OFFICE_EMAIL,
    *(seed_email(name, Role.LEARNER) for name in LEARNER_NAMES),
    *(seed_email(name, Role.INSTRUCTOR) for name in (*MORNING, *EVENING, "Vikram")),
}


def on_day(value, day=DAY):
    return datetime.combine(day, time.fromisoformat(value), IST)


def create(model, /, *, created_at=MONDAY, **fields):
    return model.objects.create(created_at=created_at, **fields)


def create_login(email, role, *, created_at=MONDAY, **fields):
    user = User(email=email, role=role, created_at=created_at, **fields)
    user.set_password(PASSWORD if email in BOOTSTRAP_EMAILS else None)
    user.save()
    return user


def seed_instructors(at):
    instructors = {}
    for index, name in enumerate((*MORNING, *EVENING, "Vikram"), start=1):
        instructors[name] = instructor = create(
            Instructor,
            created_at=at,
            name=name,
            phone=f"+910000000{index:03}",
            is_woman=name in WOMEN,
            vehicle_types=[VehicleType.SCOOTER if name in SCOOTER_INSTRUCTORS else VehicleType.CAR],
        )
        create_login(seed_email(name, Role.INSTRUCTOR), Role.INSTRUCTOR, instructor=instructor, created_at=at)
        start, end = (6, 14) if name in MORNING or name == "Vikram" else (12, 20)
        Shift.objects.bulk_create(
            Shift(
                created_at=at,
                instructor=instructor,
                weekday=weekday,
                start_time=time(start),
                end_time=time(end),
            )
            for weekday in range(7)
        )
    return instructors


def seed_vehicles(at):
    vehicles = {}
    for vehicle_type, count in ((VehicleType.CAR, 12), (VehicleType.SCOOTER, 6)):
        for number in range(1, count + 1):
            name = f"{vehicle_type.label} {number}"
            model = "Demo Compact" if name in {"Car 3", "Car 7"} else f"Demo {name}"
            vehicles[name] = vehicle = create(
                Vehicle, name=name, type=vehicle_type, model=model, registration=f"DEMO {name}", created_at=at
            )
            VehicleDueDate.objects.bulk_create(
                VehicleDueDate(
                    vehicle=vehicle,
                    kind=kind,
                    created_at=at,
                    due_on=(
                        date(2027, 1, 17)
                        if name == "Scooter 4" and kind == VehicleDueDate.Kind.INSURANCE
                        else date(2027, 12, 31)
                    ),
                )
                for kind in VehicleDueDate.Kind
            )
    return vehicles


def seed_courses(at=MONDAY):
    rows = (
        ("two-wheeler", "Two-Wheeler", 350_000, 10, 30, VehicleType.SCOOTER, False),
        ("car-learner", "Car Learner", 750_000, 20, 45, VehicleType.CAR, False),
        ("car-licence", "Car + Licence", 1_050_000, 20, 45, VehicleType.CAR, True),
        ("refresher", "Refresher", 70_000, None, 60, VehicleType.CAR, False),
    )
    return {
        code: create(
            Course,
            created_at=at,
            code=code,
            name=name,
            price_paise=price,
            included_lessons=included,
            lesson_minutes=minutes,
            vehicle_type=vehicle_type,
            has_rto_help=rto_help,
        )
        for code, name, price, included, minutes, vehicle_type, rto_help in rows
    }


def seed_people(courses):
    enrolments = {}
    scooter_learners = {
        name
        for _, vehicle, _, slots in BOARD
        if vehicle.startswith("Scooter")
        for name in slots.split()[::2]
    }
    for index, name in enumerate((*LEARNER_NAMES, "Sneha"), start=101):
        if name in scooter_learners:
            course = courses["two-wheeler"]
        elif name == "Priya":
            course = courses["car-licence"]
        else:
            course = courses["car-learner"]
        person = create(
            Person,
            created_at=on_day("17:00", date(2027, 1, 9)) if name == "Sneha" else MONDAY,
            name=name,
            email=person_email(name),
            phone=f"+910000000{index:03}",
            source="walk_in",
            wants=course.vehicle_type,
            woman_instructor_must=name == "Kavya",
            pickup_area="Demo Junction" if name == "Rohan" else "",
            pickup_address="Demo Junction gate" if name == "Rohan" else "",
        )
        if name == "Sneha":
            continue
        create_login(seed_email(name, Role.LEARNER), Role.LEARNER, person=person)
        enrolments[name] = create(
            Enrolment,
            person=person,
            course=course,
            price_paise=course.price_paise,
            included_lessons=course.included_lessons,
        )
        issued, expires = {
            "Priya": (date(2026, 12, 18), date(2027, 6, 18)),
            "Kiran": (date(2026, 8, 6), date(2027, 2, 6)),
        }.get(name, (date(2026, 12, 1), date(2027, 6, 1)))
        create(
            Licence,
            person=person,
            kind="learners",
            number=f"DEMO-LL-{index}",
            issued_on=issued,
            expires_on=expires,
        )
    for weekday in range(7):
        create(
            Availability,
            person=enrolments["Priya"].person,
            weekday=weekday,
            from_time=time(7),
            to_time=time(8, 30),
            kind="prefer",
        )
    return enrolments


def seed_lessons(instructors, vehicles, enrolments):
    def lesson(name, instructor, vehicle, start, minutes, *, kind=LessonKind.COURSE, used=False):
        enrolment = enrolments[name]
        return create(
            Lesson,
            person=enrolment.person,
            enrolment=enrolment,
            vehicle=vehicles[vehicle],
            instructor=instructors[instructor],
            starts_at=start,
            ends_at=start + timedelta(minutes=minutes),
            kind=kind,
            has_pickup=name == "Rohan",
            status=LessonStatus.COMPLETED if used else LessonStatus.CONFIRMED,
            uses_lesson=used,
        )

    for instructor, vehicle, minutes, slots in BOARD:
        for name, start in batched(slots.split(), 2, strict=True):
            lesson(name, instructor, vehicle, on_day(start), minutes)
    for name, instructor, start, minutes in CAR_7:
        if name == "Arjun":
            test = lesson(name, instructor, "Car 7", on_day(start), minutes, kind=LessonKind.TEST)
            create(RTOTest, person=test.person, kind="driving", test_on=DAY, lesson=test)
        else:
            lesson(name, instructor, "Car 7", on_day(start), minutes)
    for name, start, count in (("Priya", "07:15", 11), ("Neha", "08:30", 3)):
        for days_ago in range(1, count + 1):
            past = lesson(
                name,
                "Suresh",
                "Car 7",
                on_day(start, DAY - timedelta(days=days_ago)),
                45,
                used=True,
            )
            if name == "Priya" and days_ago == 1:
                past.note = "Practise reverse parking and holding the car steady on hill starts."
                past.save(update_fields=["note"])
                for skill in Skill.objects.filter(
                    vehicle_type="car", name__in=["Reverse parking", "Hill start", "Steering"]
                ):
                    create(
                        SkillRating,
                        lesson=past,
                        skill=skill,
                        created_at=past.ends_at,
                        rating=Level.CONFIDENT if skill.name == "Steering" else Level.NEEDS_WORK,
                    )
    # Their last lessons, which decide who and which car suits them best once Car 7 fails.
    saturday = DAY - timedelta(days=2)
    lesson("Rohan", "Anil", "Car 9", on_day("06:15", saturday), 45, used=True)
    lesson("Kavya", "Meera", "Car 3", on_day("17:00", saturday), 45, used=True)
    for name, test_date in (("Priya", date(2027, 1, 22)), ("Harsh", date(2027, 1, 16))):
        create(RTOTest, person=enrolments[name].person, kind="driving", test_on=test_date)


def _baseline(at):
    if not settings.DEMO_MODE:
        raise RuntimeError("Snapshots can only be loaded in demo mode.")

    # Clear project tables together, including rows created after seeding. Keep Django metadata
    # and don't recycle primary keys: a pre-reset bearer token must never identify a new user.
    tables = set(connection.introspection.django_table_names(only_existing=True))
    tables.difference_update({"django_content_type", "auth_permission"})
    with connection.cursor() as cursor:
        names = ", ".join(connection.ops.quote_name(table) for table in sorted(tables))
        cursor.execute(f"TRUNCATE TABLE {names}")
    office = create_login(OFFICE_EMAIL, Role.OFFICE, created_at=at)
    Skill.objects.bulk_create(initial_skills(Skill))
    Skill.objects.update(created_at=at)
    seed_questions(Question)
    Question.objects.update(created_at=at)
    return office, seed_instructors(at), seed_vehicles(at), seed_courses(at)


@transaction.atomic
def load_start():
    office, _, _, _ = _baseline(START)
    return office


@transaction.atomic
def load_monday():
    office, instructors, vehicles, courses = _baseline(MONDAY)
    create(
        Leave,
        instructor=instructors["Vikram"],
        starts_at=on_day("00:00"),
        ends_at=on_day("00:00", DAY + timedelta(days=1)),
    )
    create(
        Breakdown,
        vehicle=vehicles["Car 11"],
        reported_by=office,
        reported_at=on_day("16:00", DAY - timedelta(days=1)),
        note="At the garage",
    )
    enrolments = seed_people(courses)
    for name in ("Harsh", "Priya", "Arjun"):
        enrolment = enrolments[name]
        create(Payment, person=enrolment.person, method=Payment.Method.UPI, received_at=MONDAY,
               received_by=office, amount_paise=enrolment.price_paise // (1 if name == "Arjun" else 2))
    seed_lessons(instructors, vehicles, enrolments)
    from common.demo.business_history import seed_business_history

    seed_business_history(office, courses, vehicles)
    from learning.checklist import create_checklists

    create_checklists(Enrolment.objects.select_related("course"))
    return office
