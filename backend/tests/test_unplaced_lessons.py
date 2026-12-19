"""A lesson that drafting can't place: Office hears at once, sees the closest options and places it.

Priya must have a woman instructor, and Anil, the only instructor, isn't one. He is free at
10:00 AM every day, so each of those slots breaks that one Need, which Office may override.
"""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta

import pytest
from django.db import connection, connections, transaction

from instructors.models import Instructor, Shift
from learners.models import Availability, Person
from licensing.models import RTOTest
from scheduling.models import Lesson, UnplacedLesson

from .test_booking import free_times, selection
from .test_drafts import accept, batch, course, draft, record
from .test_move_lesson import choice
from .test_slots import TUESDAY, add_instructor, add_vehicle, at, starts

WEDNESDAY = TUESDAY + timedelta(days=1)
THURSDAY = TUESDAY + timedelta(days=2)


def items(client):
    response = client.get("/api/attention")
    assert response.status_code == 200, response.json()
    return [item for item in response.json() if item["kind"] == "unplaced-lesson"]


def item_for(client, day):
    """The item for the lesson meant for that day, such as "12 Jan"."""
    (item,) = [item for item in items(client) if f"around {day} " in item["title"]]
    return item


def look(client, item=None):
    """Open an item, as Office does, and get the lesson's closest options."""
    (item,) = [item] if item else items(client)
    response = client.get(f"/api/unplaced-lessons/{item['key'].split(':')[1]}")
    assert response.status_code == 200, response.json()
    return response.json()


def place(client, opened, option, **extra):
    """Place the lesson in one of its options, as Office does after calling the learner."""
    return client.post(
        f"/api/unplaced-lessons/{opened['id']}/place",
        {**choice(option), "reason": "Priya agreed by phone", **extra},
        format="json",
    )


@pytest.fixture
def school(office, log_in):
    return log_in(office)


@pytest.fixture
def car(db):
    return add_vehicle()


@pytest.fixture
def anil(db):
    return add_instructor("Anil")


def needs_a_woman_and_draft(priya, school, lessons=1):
    """Priya must have a woman instructor, so that none of her lessons can be placed."""
    Person.objects.filter(pk=priya.person_id).update(woman_instructor_must=True)
    course(priya, lessons)
    record(school, priya)


@pytest.fixture
def unplaced(priya, car, anil, school):
    """Priya's only lesson, which nothing can place."""
    needs_a_woman_and_draft(priya, school)


@pytest.fixture
def unfit(priya, car, anil, school):
    """As `unplaced`, and Car 1's PUC has run out, which Office may not overrule."""
    car.due_dates.filter(kind="puc").update(due_on=date(2027, 1, 1))
    needs_a_woman_and_draft(priya, school)


def test_a_lesson_that_cannot_be_placed_raises_an_item_at_once(unplaced, school, clock):
    (item,) = items(school)

    assert item["urgency"] == "now"
    assert item["title"] == "Priya's lesson around 12 Jan couldn't be placed"
    assert item["action"]["label"] == "Place lesson"
    # Her draft is held for 24 hours, and the learner is to review a whole schedule.
    assert datetime.fromisoformat(item["due_at"]) == clock.now() + timedelta(hours=24)


def test_the_closest_options_name_in_plain_words_the_need_each_would_break(
    unplaced, school, priya, anil, car
):
    opened = look(school)

    assert opened["learner"] == {"id": str(priya.person_id), "name": "Priya"}
    assert opened["phone"] == "+919800000012"
    assert starts(opened["options"]) == [at("10:00", day) for day in (TUESDAY, WEDNESDAY, THURSDAY)]
    assert opened["options"][0] == {
        "instructor": {"id": str(anil.pk), "name": "Anil"},
        "vehicle": {"id": str(car.pk), "name": "Car 1"},
        "starts_at": "2027-01-12T10:00:00+05:30",
        "ends_at": "2027-01-12T10:45:00+05:30",
        "breaks": [
            {
                "need": "WOMAN_INSTRUCTOR",
                "text": "Priya must have a woman instructor, and Anil isn't one.",
                "can_override": True,
            }
        ],
        "can_choose": True,
    }


def test_office_places_it_after_agreeing_the_need_it_breaks_and_the_item_goes(
    unplaced, school, priya, log_in
):
    opened = look(school)

    placed = place(school, opened, opened["options"][0], override=["WOMAN_INSTRUCTOR"])

    assert placed.status_code == 201, placed.json()
    assert starts([placed.json()]) == [at("10:00")]
    assert placed.json()["changed_by_school"] is True
    assert items(school) == []
    # It joins the rest of her draft, which she accepts as usual.
    learner = log_in(priya)
    scheduled = draft(learner, priya)
    assert scheduled["lessons"] == [placed.json()]
    assert scheduled["still_to_schedule"] == 0
    assert accept(learner, priya, scheduled).status_code == 200
    (upcoming,) = learner.get(f"/api/learners/{priya.person_id}/lessons").json()["upcoming"]
    assert (upcoming["id"], upcoming["status"]) == (placed.json()["id"], "confirmed")


@pytest.fixture
def accepted(priya, car, anil, school, log_in):
    """Two lessons that nothing can place. Office places the first, and Priya accepts her draft."""
    needs_a_woman_and_draft(priya, school, lessons=2)
    first = look(school, item_for(school, "12 Jan"))
    assert (
        place(school, first, first["options"][0], override=["WOMAN_INSTRUCTOR"]).status_code == 201
    )
    learner = log_in(priya)
    assert accept(learner, priya, draft(learner, priya)).status_code == 200


def test_a_lesson_placed_once_her_draft_is_accepted_is_confirmed_at_once(
    accepted, school, priya, log_in
):
    opened = look(school, item_for(school, "9 Feb"))

    placed = place(school, opened, opened["options"][0], override=["WOMAN_INSTRUCTOR"])

    assert placed.status_code == 201, placed.json()
    assert placed.json()["status"] == "confirmed"
    assert items(school) == []
    upcoming = log_in(priya).get(f"/api/learners/{priya.person_id}/lessons").json()["upcoming"]
    assert [lesson["id"] for lesson in upcoming][-1] == placed.json()["id"]


def test_once_her_draft_is_accepted_it_is_the_day_of_the_lesson_that_is_the_deadline(
    accepted, school
):
    assert item_for(school, "9 Feb")["due_at"] == "2027-02-09T23:59:59.999999+05:30"


def test_a_need_that_was_not_agreed_stops_the_placement(unplaced, school, priya, log_in):
    opened = look(school)

    refused = place(school, opened, opened["options"][0])

    assert (refused.status_code, refused.json()["code"]) == (409, "SLOT_TAKEN")
    assert refused.json()["options"] == opened["options"]
    assert len(items(school)) == 1
    assert draft(log_in(priya), priya)["lessons"] == []


@pytest.mark.parametrize("need", ["VEHICLE_FIT", "INSTRUCTOR_FREE", "LICENCE_VALID", "NONSENSE"])
def test_no_other_need_can_be_overridden(unplaced, school, need):
    opened = look(school)

    refused = place(school, opened, opened["options"][0], override=[need])

    assert (refused.status_code, refused.json()["code"]) == (422, "INVALID")
    assert len(items(school)) == 1


def test_an_option_that_breaks_any_other_need_is_shown_but_cannot_be_chosen(unfit, school, priya):
    opened = look(school)
    first = opened["options"][0]

    assert [(b["need"], b["can_override"]) for b in first["breaks"]] == [
        ("WOMAN_INSTRUCTOR", True),
        ("VEHICLE_FIT", False),
    ]
    assert first["breaks"][1]["text"] == "Car 1 is out of service, or its papers have run out."
    assert [option["can_choose"] for option in opened["options"]] == [False, False, False]
    # Agreeing the Need that can be agreed is not enough.
    refused = place(school, opened, first, override=["WOMAN_INSTRUCTOR"])
    assert (refused.status_code, refused.json()["code"]) == (409, "SLOT_TAKEN")
    assert len(items(school)) == 1


def test_only_office_can_see_or_place_it(unplaced, school, priya, suresh, log_in):
    opened = look(school)

    for user in (priya, suresh):
        client = log_in(user)
        assert client.get(f"/api/unplaced-lessons/{opened['id']}").status_code == 403
        response = place(client, opened, opened["options"][0], override=["WOMAN_INSTRUCTOR"])
        assert response.status_code == 403
    assert len(items(school)) == 1


@pytest.mark.parametrize("reason", [None, "", "  "])
def test_office_has_to_say_why(unplaced, school, reason):
    opened = look(school)
    extra = {} if reason is None else {"reason": reason}
    body = {**choice(opened["options"][0]), "override": ["WOMAN_INSTRUCTOR"], **extra}

    response = school.post(f"/api/unplaced-lessons/{opened['id']}/place", body, format="json")

    assert response.status_code == 422
    assert response.json()["field"] == "reason"
    assert len(items(school)) == 1


def test_the_item_goes_when_her_draft_lapses(unplaced, school, clock):
    opened = look(school)
    clock.advance(hours=24)

    assert items(school) == []
    for response in (
        school.get(f"/api/unplaced-lessons/{opened['id']}"),
        place(school, opened, opened["options"][0], override=["WOMAN_INSTRUCTOR"]),
    ):
        assert (response.status_code, response.json()["code"]) == (409, "DRAFT_LAPSED")


def test_drafting_again_replaces_the_item(unplaced, school, priya, clock):
    old = look(school)
    clock.advance(hours=24)

    batch(school, priya)

    (item,) = items(school)
    assert item["key"] != f"unplaced-lesson:{old['id']}"
    response = school.get(f"/api/unplaced-lessons/{old['id']}")
    assert (response.status_code, response.json()["code"]) == (409, "DRAFT_LAPSED")


def test_a_lesson_can_be_placed_only_once(unplaced, school):
    opened = look(school)
    assert (
        place(school, opened, opened["options"][0], override=["WOMAN_INSTRUCTOR"]).status_code
        == 201
    )

    again = place(school, opened, opened["options"][0], override=["WOMAN_INSTRUCTOR"])

    assert (again.status_code, again.json()["code"]) == (409, "ALREADY_EXISTS")


def test_a_woman_instructor_who_becomes_free_makes_the_lesson_placeable_without_agreement(
    unplaced, school, priya
):
    add_instructor("Meera", is_woman=True)
    opened = look(school)

    best = opened["options"][0]
    assert (best["instructor"]["name"], best["breaks"], best["can_choose"]) == ("Meera", [], True)
    assert place(school, opened, best).status_code == 201


def test_the_item_goes_when_the_learner_books_the_lesson_herself(unplaced, school, priya, log_in):
    opened = look(school)
    add_instructor("Meera", is_woman=True)
    learner = log_in(priya)
    (option, *_) = free_times(learner, priya, TUESDAY)
    assert learner.post("/api/lessons", selection(priya, option), format="json").status_code == 201

    assert items(school) == []
    response = place(school, opened, opened["options"][0])
    assert (response.status_code, response.json()["code"]) == (409, "NO_LESSONS_LEFT")


def test_lessons_with_no_day_left_for_them_raise_items_that_may_share_a_day(
    priya, school, car, anil
):
    """Her licence ends tomorrow, which holds one lesson of her three. Meera is free at 11:00."""
    add_instructor("Meera", hours=("11:00", "11:45"))
    add_vehicle(name="Car 2")
    course(priya, 3)
    record(school, priya, issued_on="2026-07-12")

    assert len(items(school)) == 2
    opened = look(school, items(school)[0])
    option = opened["options"][0]
    assert (option["instructor"]["name"], starts([option])) == ("Meera", [at("11:00")])
    assert option["breaks"] == [
        {
            "need": "ONE_A_DAY",
            "text": "Priya already has a lesson or driving test that day.",
            "can_override": True,
        }
    ]
    assert place(school, opened, option, override=["ONE_A_DAY"]).status_code == 201
    assert len(items(school)) == 1


def cant_do_tuesdays(priya, **_):
    Availability.objects.create(
        person=priya.person, weekday=1, from_time="06:00", to_time="20:00", kind="cant"
    )


def has_no_shifts(**_):
    Shift.objects.all().delete()


def teaches_only_scooters(**_):
    Instructor.objects.update(vehicle_types=["scooter"])


@pytest.mark.parametrize(
    ("change", "need", "text", "can_override"),
    [
        (cant_do_tuesdays, "LEARNER_AVAILABLE", "It's at a time Priya said they can't do.", True),
        (
            has_no_shifts,
            "INSTRUCTOR_ON_SHIFT",
            "Anil isn't on shift then, or is on a break or leave.",
            False,
        ),
        (
            teaches_only_scooters,
            "INSTRUCTOR_QUALIFIED",
            "Anil doesn't teach this kind of vehicle.",
            False,
        ),
    ],
)
def test_each_need_is_put_in_plain_words(
    priya, car, anil, school, change, need, text, can_override
):
    # Her driving test on Wednesday leaves Tuesday as the one day to search.
    RTOTest.objects.create(person=priya.person, kind="driving", test_on=WEDNESDAY)
    change(priya=priya)
    course(priya, 1)
    record(school, priya)

    (broken,) = look(school)["options"][0]["breaks"]

    assert broken == {"need": need, "text": text, "can_override": can_override}


def test_who_placed_it_and_why_is_recorded(unplaced, school, office):
    opened = look(school)
    place(school, opened, opened["options"][0], override=["WOMAN_INSTRUCTOR"])

    row = UnplacedLesson.objects.get(pk=opened["id"])

    assert (row.placed_by, row.reason, row.overridden) == (
        office,
        "Priya agreed by phone",
        ["WOMAN_INSTRUCTOR"],
    )


def test_a_licence_with_no_day_left_still_raises_items_with_nothing_to_choose(
    priya, school, car, anil
):
    """Her licence ends today, so that no day is left for any of her lessons."""
    course(priya, 2)
    record(school, priya, issued_on="2026-07-11")

    assert len(items(school)) == 2
    options = look(school, items(school)[0])["options"]
    assert [option["can_choose"] for option in options] == [False] * len(options)
    assert all(option["breaks"][-1]["need"] == "LICENCE_VALID" for option in options)


def test_a_learner_can_still_accept_her_draft_after_office_shares_a_day_in_it(
    priya, school, car, anil, log_in
):
    add_instructor("Meera", hours=("11:00", "11:45"))
    add_vehicle(name="Car 2")
    course(priya, 2)
    record(school, priya, issued_on="2026-07-12")
    opened = look(school)
    assert place(school, opened, opened["options"][0], override=["ONE_A_DAY"]).status_code == 201

    learner = log_in(priya)
    accepted = accept(learner, priya, draft(learner, priya))

    assert accepted.status_code == 200, accepted.json()
    assert len(learner.get(f"/api/learners/{priya.person_id}/lessons").json()["upcoming"]) == 2


def wait_until_this_transaction_blocks_another():
    for _ in range(200):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT count(*) FROM pg_locks"
                " WHERE NOT granted AND pg_backend_pid() = ANY(pg_blocking_pids(pid))"
            )
            if cursor.fetchone()[0]:
                return
        time.sleep(0.05)
    raise AssertionError("Nothing waited for a lock.")


@pytest.mark.django_db(transaction=True)
def test_a_lesson_placed_while_the_learner_is_accepting_her_draft_is_confirmed(
    priya, school, car, anil, log_in
):
    needs_a_woman_and_draft(priya, school, lessons=2)
    first = look(school, item_for(school, "12 Jan"))
    place(school, first, first["options"][0], override=["WOMAN_INSTRUCTOR"])
    opened = look(school, item_for(school, "9 Feb"))
    learner = log_in(priya)

    def place_in_another_connection():
        try:
            return place(school, opened, opened["options"][0], override=["WOMAN_INSTRUCTOR"])
        finally:
            connections.close_all()

    with ThreadPoolExecutor(1) as pool:
        with transaction.atomic():
            assert accept(learner, priya, draft(learner, priya)).status_code == 200
            placing = pool.submit(place_in_another_connection)
            wait_until_this_transaction_blocks_another()
        placed = placing.result(timeout=10)

    assert (placed.status_code, placed.json()["status"]) == (201, "confirmed")


def test_an_item_that_has_gone_stays_away_while_a_lesson_is_in_progress(
    accepted, school, priya, log_in, clock
):
    opened = look(school)
    add_instructor("Meera", is_woman=True)
    learner = log_in(priya)
    (option, *_) = free_times(learner, priya, WEDNESDAY)
    assert learner.post("/api/lessons", selection(priya, option), format="json").status_code == 201
    assert items(school) == []

    clock.set(at("10:10", WEDNESDAY))  # Its instructor marks it as complete only afterwards.

    assert items(school) == []
    response = place(school, opened, opened["options"][0], override=["WOMAN_INSTRUCTOR"])
    assert (response.status_code, response.json()["code"]) == (409, "NO_LESSONS_LEFT")


def test_a_day_that_office_did_not_share_still_holds_one_lesson_when_accepting(
    priya, school, car, anil, log_in
):
    course(priya, 2)
    record(school, priya)
    learner = log_in(priya)
    scheduled = draft(learner, priya)
    first, second = scheduled["lessons"]
    Lesson.objects.filter(pk=first["id"]).update(changed_by_school=True)
    test_on = datetime.fromisoformat(second["starts_at"]).date()
    RTOTest.objects.create(person=priya.person, kind="driving", test_on=test_on)

    refused = accept(learner, priya, scheduled)

    assert (refused.status_code, refused.json()["code"]) == (409, "SLOT_TAKEN")
