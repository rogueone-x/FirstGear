"""A month at FirstGear around today, covering the scenes in PROBLEM_STATEMENT.md.

Unlike the `start` and `monday` snapshots, every date is relative to the clock, so it can be used
without freezing it. `manage.py seed_data` loads it.
"""

from collections import defaultdict
from datetime import time, timedelta
from io import BytesIO
from itertools import batched, count
from random import Random
from uuid import UUID

from django.contrib.auth.hashers import make_password
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from PIL import Image

from accounts.management.commands.create_demo_logins import PASSWORD
from accounts.models import Role, User
from common import clock
from common.demo.monday import (
    BOARD,
    CAR_7,
    IST,
    baseline,
    create,
    create_login,
    on_day,
    person_email,
    seed_email,
)
from config.school import EXTRA_LESSON_PAISE, PICKUP_BUFFER, PRACTICE_PASS_MARK
from courses.models import Enrolment
from crm.models import FollowUp
from documents.models import Document
from finance.models import Charge, Payment
from fleet.models import Breakdown, Fine, VehicleDueDate, VehicleExpense
from instructors.models import Instructor, Leave, Shift
from learners.models import Availability, Person, ShareLink
from learning.checklist import create_checklists
from learning.models import (
    ChecklistItem,
    DrivingReadiness,
    Level,
    PracticeAttempt,
    Skill,
    SkillRating,
)
from licensing.models import Licence, RTOTest
from licensing.services import learner_expiry
from notifications.models import Message
from scheduling.drafts import draft_locked_people
from scheduling.models import Lesson, LessonKind, LessonStatus

SEED = 60
HISTORY_LEARNERS = 40
METHODS = list(Payment.Method)
SHARE_TOKEN = "demo-progress-link-for-priyas-parent"

# Who teaches in which vehicle when past lessons are filled in.
PAIRS = {
    "car": [("Anil", "Car 1"), ("Deepa", "Car 2"), ("Farhan", "Car 5"), ("Suresh", "Car 7"),
            ("Meera", "Car 4"), ("Sunil", "Car 6"), ("Lakshmi", "Car 8")],
    "scooter": [("Ganesh", "Scooter 1"), ("Pooja", "Scooter 2")],
}
EVENING = {"Meera", "Sunil", "Lakshmi", "Pooja"}
BREAKS = {True: (time(15, 45), time(16)), False: (time(12, 30), time(13))}

# Lessons already used. The rest of the board gets a number from the fixed random seed.
USED = {"Priya": 11, "Neha": 3, "Nikhil": 16, "Yash": 20, "Arjun": 20, "Rohan": 5, "Kavya": 8}
PICKUPS = {
    "Rohan": "Kothrud", "Priya": "Karve Nagar", "Sana": "Aundh", "Kabir": "Baner", "Isha": "Warje",
}
ONLINE_TEST = ("Aarav", "Bhavna", "Chirag", "Devika", "Eshan",
               "Falguni", "Gaurav", "Harini", "Imran", "Juhi")
FIRST = ("Aditi", "Bharat", "Chetan", "Disha", "Ekta", "Faisal", "Geeta", "Hitesh", "Indu",
         "Jatin", "Komal", "Lalit", "Madhu", "Naveen", "Ojas", "Pankaj", "Rekha", "Sameer")
LAST = ("Kulkarni", "Deshmukh", "Shaikh", "Patil", "Joshi", "Pawar", "Fernandes", "Gaikwad")


class Month:
    def __init__(self, office, instructors, vehicles, courses, now):
        self.office, self.instructors, self.vehicles = office, instructors, vehicles
        self.courses, self.now = courses, now
        self.today = now.astimezone(IST).date()
        self.rng = Random(SEED)
        self.phones = count(101)
        self.busy = defaultdict(list)
        self.skills = {
            kind: list(Skill.objects.filter(vehicle_type=kind).order_by("position"))
            for kind in PAIRS
        }

    def day(self, offset):
        return self.today + timedelta(days=offset)

    def at(self, offset, value="11:00"):
        """That time on a day relative to today, but a past or present day is never in the future."""
        when = on_day(value, self.day(offset))
        return min(when, self.now) if offset <= 0 else when

    # People

    def person(self, name, joined, wants="car", **fields):
        return create(
            Person, created_at=joined, name=name, wants=wants,
            phone=f"+910000000{next(self.phones):03}",
            email=person_email(name.replace(" ", ".")),
            **{"source": self.rng.choice(("call", "walk_in", "whatsapp")), **fields},
        )

    def learner(self, name, code, joined, *, paid=1.0, licence=None, lessons=None, **fields):
        """Enrol someone `joined` days ago. `licence` is how many days ago theirs was issued."""
        course = self.courses[code]
        joined_at = self.at(-joined)
        person = self.person(
            name, joined_at - timedelta(days=min(joined, 2)), course.vehicle_type,
            self_reported_licence_status=(
                "none" if licence is None else "full" if course.is_refresher else "learners"
            ),
            **fields,
        )
        create_login(
            seed_email(name.replace(" ", "."), Role.LEARNER), Role.LEARNER,
            person=person, created_at=joined_at,
        )
        enrolment = create(
            Enrolment, created_at=joined_at, person=person, course=course,
            price_paise=course.price_paise * (lessons or 1),
            included_lessons=lessons or course.included_lessons,
        )
        if licence is not None:
            self.licence(person, licence, full=course.is_refresher)
        first = enrolment.price_paise if joined < 5 and paid == 1 else enrolment.price_paise // 2
        if paid:
            self.payment(person, first, joined_at)
        if paid == 1 and first < enrolment.price_paise:
            self.payment(person, enrolment.price_paise - first, self.at(-joined // 2))
        return enrolment

    def licence(self, person, days_ago, *, full=False):
        issued = self.day(-days_ago)
        expires = issued.replace(year=issued.year + 20, day=min(issued.day, 28))
        create(
            Licence, created_at=self.at(-days_ago), person=person,
            kind="full" if full else "learners", number=f"DEMO-{'DL' if full else 'LL'}-{person.pk}",
            issued_on=issued, expires_on=expires if full else learner_expiry(issued),
        )

    def payment(self, person, amount, when):
        create(Payment, created_at=when, received_at=when, person=person, amount_paise=amount,
               method=self.rng.choice(METHODS), received_by=self.office)

    def charge(self, person, kind, description, amount, when, lesson=None):
        create(Charge, created_at=when, person=person, kind=kind, description=description,
               amount_paise=amount, lesson=lesson)

    # Lessons

    def is_free(self, start, end, *who):
        return all(end <= a or b <= start for key in who for a, b in self.busy[key])

    def lesson(self, owner, instructor, vehicle, start, *, kind=LessonKind.COURSE, status=None,
               uses=None, minutes=None):
        """Put one lesson on the timetable, or return None if anyone it needs is busy."""
        enrolment = owner if isinstance(owner, Enrolment) else None
        person = enrolment.person if enrolment else owner
        minutes = minutes or (enrolment.course.lesson_minutes if enrolment else 45)
        end = start + timedelta(minutes=minutes)
        pickup = bool(person.pickup_address) and kind != LessonKind.TEST
        begins = start - PICKUP_BUFFER if pickup else start
        status = status or (LessonStatus.COMPLETED if end <= self.now else LessonStatus.CONFIRMED)
        if status not in (LessonStatus.CANCELLED_BY_LEARNER, LessonStatus.CANCELLED_BY_SCHOOL):
            keys = (instructor, vehicle, f"person {person.pk}")
            if not self.is_free(begins, end, *keys):
                return None
            for key in keys:
                self.busy[key].append((begins, end))
        if uses is None:
            uses = kind == LessonKind.COURSE and status == LessonStatus.COMPLETED
        return create(
            Lesson, created_at=min(start - timedelta(days=2), self.now), person=person,
            enrolment=enrolment, instructor=self.instructors[instructor],
            vehicle=self.vehicles[vehicle], kind=kind, starts_at=start, ends_at=end,
            has_pickup=pickup, status=status, uses_lesson=uses,
        )

    def any_lesson(self, enrolment, pair, day, **fields):
        """A lesson at the first free time on that day, with their usual pair if possible."""
        pairs = PAIRS[enrolment.course.vehicle_type]
        for instructor, vehicle in [pair, *(p for p in pairs if p != pair)]:
            first = 12 if instructor in EVENING else 6
            minutes = fields.get("minutes") or enrolment.course.lesson_minutes
            pause = [on_day(t.isoformat(), day) for t in BREAKS[instructor in EVENING]]
            for step in range(30):
                start = on_day(f"{first:02}:15", day) + timedelta(minutes=15 * step)
                end = start + timedelta(minutes=minutes)
                if end > on_day(f"{first + 8:02}:00", day):
                    break
                if start < pause[1] and pause[0] < end:
                    continue
                lesson = self.lesson(enrolment, instructor, vehicle, start, **fields)
                if lesson:
                    return lesson
        raise RuntimeError(f"No free time on {day} for {enrolment.person.name}")

    def rate(self, lesson, number, weak=()):
        """The instructor's note and ratings: two skills each time, improving over the course."""
        skills = self.skills[lesson.enrolment.course.vehicle_type]
        chosen = [skills[(number * 2 + i) % len(skills)] for i in range(2)]
        chosen += [skill for skill in skills if skill.name in weak and skill not in chosen]
        share = number / lesson.enrolment.included_lessons
        level = (Level.NEEDS_WORK if share < 0.25
                 else Level.GETTING_THERE if share < 0.65 else Level.CONFIDENT)
        SkillRating.objects.bulk_create(
            SkillRating(
                created_at=lesson.ends_at, lesson=lesson, skill=skill,
                rating=Level.NEEDS_WORK if skill.name in weak else level,
            )
            for skill in chosen
        )
        lesson.note = f"Practised {' and '.join(skill.name.lower() for skill in chosen[:2])}."
        lesson.save(update_fields=["note"])

    def course(self, enrolment, pair, days_ago, used):
        """`used` past lessons, the first of them `days_ago` days ago. Returns the last day."""
        day = self.day(-days_ago)
        for number in range(1, used + 1):
            self.rate(self.any_lesson(enrolment, pair, day), number)
            day += timedelta(days=self.rng.choice((1, 1, 2)))
        return day

    def driving_test(self, enrolment, pair, day, result="pending", attempt=1, start=None):
        fields = {"kind": LessonKind.TEST, "minutes": 60}
        lesson = (self.lesson(enrolment, *pair, start, **fields) if start
                  else self.any_lesson(enrolment, pair, day, **fields))
        when = lesson.ends_at
        create(RTOTest, created_at=min(when, self.now), person=enrolment.person, kind="driving",
               test_on=day, attempt=attempt, result=result, lesson=lesson)
        if result == "passed":
            create(Message, created_at=when, person=enrolment.person, kind="driving-pass",
                   subject="You passed your driving test!", email_status="sent",
                   body="Congratulations! Reply with a review of your lessons or ask Office about "
                        "the Refresher course.")

    def ready(self, enrolment, instructor, days_ago):
        when = self.at(-days_ago, "18:00")
        create(DrivingReadiness, created_at=when, enrolment=enrolment, confirmed_at=when,
               instructor=self.instructors[instructor])


def seed_school(m):
    """Pay rates, breaks, papers, running costs, breakdowns."""
    for index, instructor in enumerate(m.instructors.values()):
        instructor.hourly_rate_paise = 25_000 + index % 4 * 2_500
    Instructor.objects.bulk_update(m.instructors.values(), ["hourly_rate_paise"])
    for evening, (start, end) in BREAKS.items():
        Shift.objects.filter(start_time=time(12 if evening else 6)).update(
            break_start=start, break_end=end
        )
    due = {
        ("Scooter 4", "insurance"): 6,  # Runs out next week
        ("Car 5", "service"): 3,
        ("Car 12", "puc"): -2,  # Missed
    }
    papers = list(VehicleDueDate.objects.select_related("vehicle"))
    for index, paper in enumerate(papers):
        paper.due_on = m.day(due.get((paper.vehicle.name, paper.kind), 60 + index * 37 % 280))
    VehicleDueDate.objects.bulk_update(papers, ["due_on"])

    def spend(name, kind, rupees, days_ago):
        create(VehicleExpense, created_at=m.at(-days_ago, "19:00"), vehicle=m.vehicles[name],
               kind=kind, amount_paise=rupees * 100, spent_on=m.day(-days_ago))

    def broke_down(name, days_ago, note, hours=2):
        when = m.at(-days_ago, "14:00")
        create(Breakdown, created_at=when, vehicle=m.vehicles[name], reported_by=m.office,
               reported_at=when, returned_at=when + timedelta(hours=hours) if hours else None,
               note=note)

    for index, (name, vehicle) in enumerate(m.vehicles.items()):
        is_car = vehicle.type == "car"
        for days_ago in range(index % 7, 119, 7):
            spend(name, "fuel", m.rng.randrange(900, 1600) if is_car else m.rng.randrange(150, 300),
                  days_ago)
        spend(name, "service", 3500 if is_car else 900, 20 + index * 4)
        spend(name, "insurance", 14000 if is_car else 2500, 25 + index * 5)
    for days_ago, note in ((104, "Battery dead"), (83, "Would not start"), (61, "Starter motor"),
                           (40, "Would not start"), (22, "Overheated"), (8, "Battery dead")):
        broke_down("Car 7", days_ago, note)
        spend("Car 7", "repair", m.rng.randrange(1200, 4500), days_ago)
    broke_down("Car 2", 47, "Flat tyre")
    spend("Car 2", "repair", 600, 47)
    broke_down("Car 11", 1, "Clutch replacement, at the garage", hours=None)
    spend("Car 11", "repair", 7800, 1)

    create(Leave, created_at=m.now, instructor=m.instructors["Vikram"], reason="Called in sick",
           starts_at=on_day("00:00", m.today), ends_at=on_day("00:00", m.day(2)))
    create(Leave, created_at=m.at(-3), instructor=m.instructors["Suresh"], reason="Family wedding",
           starts_at=on_day("00:00", m.day(4)), ends_at=on_day("00:00", m.day(8)))


def seed_board(m):
    """The 7 AM rush, today and tomorrow: 15 learners before 9 AM, then the rest of the Day."""
    rows = [
        (name, instructor, vehicle, start)
        for instructor, vehicle, _, slots in BOARD
        for name, start in batched(slots.split(), 2, strict=True)
    ]
    rows += [(name, instructor, "Car 7", start) for name, instructor, start, _ in CAR_7]
    rows += [("Tanmay", "Vikram", "Car 10", "07:00"), ("Esha", "Vikram", "Car 10", "08:00")]
    enrolments = {}
    for index, (name, instructor, vehicle, start) in enumerate(rows):
        scooter = vehicle.startswith("Scooter")
        code = ("two-wheeler" if scooter else "car-licence" if name in ("Priya", "Arjun")
                else ("car-learner", "car-learner", "car-licence")[index % 3])
        used = USED.get(name) or m.rng.randrange(1, 8 if scooter else 15)
        area = PICKUPS.get(name, "")
        joined = used * 2 + 3
        row = enrolments[name] = m.learner(
            name, code, joined, licence=joined + 1, paid=0.5 if index % 3 == 0 or name == "Priya" else 1,
            woman_instructor_must=name in ("Kavya", "Asha"), pickup_area=area,
            pickup_address=f"Demo House {index}, {area}, Pune" if area else "",
        )
        weak = ("Hill start", "Reverse parking") if name == "Priya" else ()
        for number in range(1, used + 1):
            past = m.lesson(row, instructor, vehicle, on_day(start, m.day(-2 * (used - number + 1))))
            m.rate(past, number, weak if number > used - 4 else ())
            if name == "Priya" and number == used:
                past.note = ("Steering is fine. Reverse parking and the hill start still go wrong: "
                             "practise holding the car on the clutch.")
                past.save(update_fields=["note"])
                SkillRating.objects.update_or_create(
                    lesson=past, skill=next(s for s in m.skills["car"] if s.name == "Steering"),
                    defaults={"rating": Level.CONFIDENT, "created_at": past.ends_at},
                )
        if name == "Arjun":
            # On test day he gets Car 7, which he practised in.
            m.driving_test(row, (instructor, vehicle), m.day(1), start=on_day(start, m.day(1)))
            m.ready(row, instructor, 2)
            continue
        kind = LessonKind.EXTRA if name == "Yash" else LessonKind.COURSE
        offsets = [1, 3, 5] if instructor == "Vikram" else [0, 1, 3, 5]
        if kind == LessonKind.EXTRA:
            offsets = [-1, 0, 1]  # All 20 used, so these are charged
        for offset in offsets[: None if kind == LessonKind.EXTRA else row.included_lessons - used]:
            lesson = m.lesson(row, instructor, vehicle, on_day(start, m.day(offset)), kind=kind)
            if kind == LessonKind.EXTRA:
                m.charge(row.person, "extra_lesson", "Extra Lesson", EXTRA_LESSON_PAISE,
                         lesson.created_at, lesson)

    # Cancelled within 3 hours, so it still counts; cancelled in time, so it doesn't; a no-show.
    for name, status, uses in (
        ("Manoj", LessonStatus.CANCELLED_BY_LEARNER, True),
        ("Zoya", LessonStatus.CANCELLED_BY_LEARNER, False),
        ("Om", LessonStatus.NO_SHOW, True),
    ):
        _, instructor, vehicle, start = next(row for row in rows if row[0] == name)
        m.lesson(enrolments[name], instructor, vehicle, on_day(start, m.day(-1)), status=status, uses=uses)

    priya = enrolments["Priya"]
    create(RTOTest, created_at=m.at(-1), person=priya.person, kind="driving", test_on=m.day(11))
    create(ShareLink, created_at=m.at(-10), person=priya.person, token=SHARE_TOKEN)
    for weekday in range(7):
        create(Availability, created_at=m.at(-20), person=priya.person, weekday=weekday,
               from_time=time(7), to_time=time(8, 30), kind="prefer")
        if weekday < 5:
            create(Availability, created_at=m.at(-20), person=enrolments["Isha"].person,
                   weekday=weekday, from_time=time(9, 30), to_time=time(18), kind="cant")


def seed_enquiries(m):
    """First contact: scooter, nervous with a trial, a son who just turned 18, and forgotten ones."""
    def follow_up(person, note, when):
        create(FollowUp, created_at=when, person=person, by_user=m.office, note=note)

    m.person("Sneha", m.now - timedelta(hours=27), "scooter", source="call",
             self_reported_licence_status="none", pickup_address="Demo College Hostel, Pune")
    rahul = m.person("Rahul", m.at(-2), source="whatsapp", self_reported_licence_status="learners",
                     pickup_address="Demo Office Park, Hinjewadi, Pune", pickup_area="Hinjewadi")
    follow_up(rahul, "Nervous beginner. Wants a trial lesson before deciding.", m.at(-1))
    m.licence(rahul, 12)
    m.lesson(rahul, "Deepa", "Car 3", on_day("11:15", m.day(1)), kind=LessonKind.TRIAL)
    meghna = m.person("Meghna", m.at(-5), source="call", self_reported_licence_status="learners")
    follow_up(meghna, "Trial went well. Ready to join Car Learner.", m.at(-1, "18:00"))
    m.licence(meghna, 30)
    m.lesson(meghna, "Lakshmi", "Car 3", on_day("14:30", m.day(-1)), kind=LessonKind.TRIAL)
    karan = m.person("Karan", m.now, source="walk_in", self_reported_licence_status="none",
                     pickup_address="Demo Society, Kothrud, Pune", pickup_area="Kothrud")
    follow_up(karan, "Father walked in to enrol him. Just turned 18, no licence yet.", m.now)
    for index in range(12):
        when = m.at(-8 - index * 9)
        lost = m.person(f"{FIRST[index]} {LAST[-1 - index % 4]}", when, "scooter" if index % 3 else "car")
        follow_up(lost, "Called back. Not joining for now.", when + timedelta(hours=5))


def seed_licence_track(m):
    """Every stage from joining to a passed test, with the dates that are easily missed."""
    # Next week's online test: four are Theory-Ready, four are not yet, two haven't practised.
    monday = m.day(7 - m.today.weekday())
    for index, name in enumerate(ONLINE_TEST):
        code = ("car-licence", "two-wheeler", "car-learner")[index % 3]
        row = m.learner(name, code, 5 + index, paid=0.5)
        create(RTOTest, created_at=m.at(-2), person=row.person, kind="learners",
               test_on=monday + timedelta(days=index % 5))
        scores = (4, 8, 7, 9) if index < 4 else (8, 5, 6) if index < 8 else ()
        for number, score in enumerate(scores):
            when = m.at(number - len(scores), "20:30")
            create(PracticeAttempt, created_at=when, taken_at=when, person=row.person, score=score,
                   passed=score >= PRACTICE_PASS_MARK, test_id=UUID(int=m.rng.getrandbits(128)))
        if code == "car-licence":
            m.charge(row.person, "government_fee", "Learner's Licence fee (RTO)", 20_000, m.at(-2))

    pair = ("Anil", "Car 1")
    kiran = m.learner("Kiran", "car-licence", 160, licence=163)  # Runs out in about 3 weeks
    m.course(kiran, pair, 60, 9)
    lata = m.learner("Lata", "car-learner", 185, licence=188, paid=0.5)  # Already run out
    m.course(lata, pair, 70, 6)
    harsh = m.learner("Harsh", "car-learner", 45, licence=48, paid=0.5)  # Owes half, test is close
    m.course(harsh, ("Sunil", "Car 6"), 42, 18)
    m.ready(harsh, "Sunil", 4)
    m.driving_test(harsh, ("Sunil", "Car 6"), m.day(5))
    varun = m.learner("Varun", "car-licence", 50, licence=52)  # Failed, needs a new date
    m.course(varun, ("Farhan", "Car 5"), 48, 20)
    m.driving_test(varun, ("Farhan", "Car 5"), m.day(-2), "failed")
    tanvi = m.learner("Tanvi", "car-licence", 50, licence=52)  # Passed: review and next course
    m.course(tanvi, ("Deepa", "Car 2"), 48, 20)
    m.driving_test(tanvi, ("Deepa", "Car 2"), m.day(-3), "passed")
    for row in (harsh, varun, tanvi):
        m.charge(row.person, "government_fee", "Driving test fee (RTO)", 30_000, m.at(-6))
    for row in (varun, tanvi):
        m.payment(row.person, 30_000, m.at(-5))
    m.charge(harsh.person, "licence_service", "Driving test booking help", 50_000, m.at(-6))

    vandana = m.learner("Vandana", "refresher", 8, licence=2000, lessons=5)
    m.course(vandana, ("Meera", "Car 4"), 6, 2)
    m.any_lesson(vandana, ("Meera", "Car 4"), m.day(2))


def seed_history(m):
    """Learners who finished over the last months, so that Business has something to compare."""
    codes = ("car-learner", "two-wheeler", "car-licence", "car-learner", "two-wheeler", "refresher")
    for index in range(HISTORY_LEARNERS):
        joined = 118 - index * 76 // (HISTORY_LEARNERS - 1)
        code = codes[index % len(codes)]
        refresher = code == "refresher"
        row = m.learner(
            f"{FIRST[index % 18]} {LAST[(index // 18) % 4]}", code, joined,
            licence=3000 if refresher else joined + 1, lessons=4 if refresher else None,
            paid=0.5 if index % 9 == 4 else 1,
        )
        pair = m.rng.choice(PAIRS[row.course.vehicle_type])
        last = m.course(row, pair, joined - 1, row.included_lessons)
        if refresher:
            continue
        test_on = max(last, m.day(36 - joined))
        person, attempt = row.person, 1
        if code == "car-licence":
            m.charge(person, "government_fee", "Driving test fee (RTO)", 30_000, m.at(-joined + 20))
            m.payment(person, 30_000, m.at(-joined + 21))
        else:
            m.charge(person, "licence_service", "Licence form help", 50_000, m.at(-joined + 20))
            m.payment(person, 50_000, m.at(-joined + 21))
        if index % 4 == 1 and test_on + timedelta(days=12) < m.today:
            m.driving_test(row, pair, test_on, "failed")
            extra = m.any_lesson(row, pair, test_on + timedelta(days=4), kind=LessonKind.EXTRA)
            m.charge(person, "extra_lesson", "Extra Lesson", EXTRA_LESSON_PAISE, extra.created_at, extra)
            m.payment(person, EXTRA_LESSON_PAISE, extra.ends_at)
            test_on, attempt = test_on + timedelta(days=12), 2
        m.driving_test(row, pair, test_on, "passed", attempt)


def seed_fines(m):
    """One to trace to a lesson, one nobody was teaching in, and one already settled."""
    def lesson_in(name, skip=0):
        return Lesson.objects.filter(
            vehicle=m.vehicles[name], status=LessonStatus.COMPLETED
        ).order_by("-starts_at")[skip]

    jumped, parked = lesson_in("Car 2", 3), lesson_in("Car 6", 6)
    create(Fine, created_at=m.at(-1), vehicle=jumped.vehicle, amount_paise=100_000,
           happened_at=jumped.starts_at + timedelta(minutes=20), reason="Jumped a red light")
    create(Fine, created_at=m.at(-1), vehicle=m.vehicles["Car 9"], amount_paise=50_000,
           happened_at=m.at(-6, "21:40"), reason="No parking")
    create(Fine, created_at=m.at(-1), vehicle=parked.vehicle, amount_paise=50_000,
           happened_at=parked.starts_at + timedelta(minutes=10), reason="Stopped on a zebra crossing",
           lesson=parked, confirmed_at=m.now)


def seed_paperwork(m):
    """Documents, signatures and class counts for everyone enrolled so far."""
    files = {}
    for kind in (*Document.KINDS, "signature"):
        files[kind] = name = f"seed/{kind}.png"
        if not default_storage.exists(name):
            image = BytesIO()
            Image.new("RGB", (320, 200), "#dbe4ee").save(image, "PNG")
            default_storage.save(name, ContentFile(image.getvalue()))
    rows = list(Enrolment.objects.select_related("course", "person"))
    for row in rows:
        row.signature_file, row.signed_at = files["signature"], row.created_at
    Enrolment.objects.bulk_update(rows, ["signature_file", "signed_at"])
    waiting = {"Aarav", "Bhavna"}  # Uploaded, and not yet checked by Office
    Document.objects.bulk_create(
        Document(
            created_at=row.created_at, person=row.person, kind=kind, file=files[kind],
            checked_at=None if row.person.name in waiting else row.created_at,
            checked_by=None if row.person.name in waiting else m.office,
        )
        for row in rows for kind in Document.KINDS
    )
    create_checklists(rows)
    items = list(ChecklistItem.objects.select_related("enrolment"))
    for item in items:
        used = item.enrolment.included_lessons - item.enrolment.lessons_left
        item.done = item.total * used // item.enrolment.included_lessons
    ChecklistItem.objects.bulk_update(items, ["done"])


def seed_new_joiner(m):
    """Just enrolled: nothing uploaded or signed, and a drafted schedule to accept within a day."""
    row = m.learner("Ishaan", "car-licence", 0, licence=2, paid=0.5)
    create_checklists([row])
    draft_locked_people([row.person], m.now)


@transaction.atomic
def load_month():
    """Replace everything in the database. Returns the Office login."""
    now = clock.now()
    office, instructors, vehicles, courses = baseline(now - timedelta(days=200))
    month = Month(office, instructors, vehicles, courses, now)
    for seed in (seed_school, seed_board, seed_enquiries, seed_licence_track, seed_history,
                 seed_fines, seed_paperwork, seed_new_joiner):
        seed(month)
    # Everyone can log in. create_demo_logins turns these off once demo mode is off.
    User.objects.update(password=make_password(PASSWORD))
    return office
