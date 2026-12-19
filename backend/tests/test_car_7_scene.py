"""Ticket 10: the entire Car 7 scene, reset between two takes, at the HTTP seam."""

from datetime import timedelta

from instructors.models import Instructor
from learners.models import Person
from scheduling.models import Lesson

from .test_monday_snapshot import client_for, demo_mode, demo_office, load_snapshot, mode  # noqa: F401
from .test_recovery_plan import MONDAY, at, by_learner, chosen, report, reviewed
from .test_slots import add_lesson


def test_car_7_scene_twice_from_monday(demo_office, mailoutbox):  # noqa: F811
    office = demo_office
    for _ in range(2):
        emails_before = len(mailoutbox)
        office = load_snapshot(office)
        suresh_login = office.post("/api/demo/login-as", {"email": "instructor@example.com"})
        suresh = client_for(suresh_login.json()["token"])
        car = next(v for v in office.get("/api/day").json()["vehicles"] if v["name"] == "Car 7")
        before = {lesson["id"]: lesson for lesson in office.get("/api/day").json()["lessons"]}
        future = add_lesson(
            Person.objects.get(name="Rohan"), Instructor.objects.get(name="Suresh"),
            Lesson.objects.get(pk=next(i for i in before if before[i]["learner"]["name"] == "Rohan")).vehicle,
            at("07:15", MONDAY + timedelta(days=1)),
        )

        reported = report(suresh, car["id"])
        attention = office.get("/api/attention").json()
        assert attention[0]["kind"] == "breakdown"
        assert attention[0]["action"]["target"].endswith(f"/{reported['recovery_plan_id']}")
        assert any(item["key"] == f"breakdown-later:{car['id']}" and "Rohan" in item["detail"]
                   for item in attention)
        assert all(item["vehicle"] == before[item["id"]]["vehicle"] for item in
                   office.get("/api/day").json()["lessons"] if item["id"] in before)
        plan_id = reported["recovery_plan_id"]
        plan_url = f"/api/recovery-plans/{reported['recovery_plan_id']}"
        plan = office.get(plan_url).json()
        assert len(plan["items"]) == 5
        assert plan["waiting"]["learner"]["name"] == "Rohan"
        assert plan["waiting"]["phone"]
        assert sum(i["chosen"] is not None for i in plan["items"]) == 4
        assert chosen(by_learner(plan)["Rohan"])[0:2] == ("Car 9", "Anil")

        approved = office.post(f"{plan_url}/approve", reviewed(office, plan_id)).json()
        assert len(approved["applied"]) == 4
        assert approved["stale"] == []
        assert approved["undecided"] == [by_learner(plan)["Arjun"]["id"]]
        after = office.get(plan_url).json()
        assert sum(item["told"] for item in after["items"]) == 4
        moved = {lesson["learner"]["name"]: lesson for lesson in office.get("/api/day").json()["lessons"]}
        assert moved["Priya"]["vehicle"]["name"] == "Car 3"
        assert moved["Neha"]["vehicle"]["name"] == "Car 3"
        assert moved["Rohan"]["vehicle"]["name"] == "Car 9"
        today = suresh.get("/api/instructors/me/today").json()
        assert any(lesson["learner"]["name"] == "Priya" and
                   lesson["vehicle"]["name"] == "Car 3" and lesson["changed_by_school"]
                   for lesson in today["lessons"])
        assert future.vehicle_id == int(car["id"])
        assert any(item["kind"] == "breakdown-later" for item in office.get("/api/attention").json())
        arjun = by_learner(after)["Arjun"]
        assert office.put(f"{plan_url}/items/{arjun['id']}", {"chosen": 0, **reviewed(office, plan_id)},
                          format="json").status_code == 200
        assert office.post(f"{plan_url}/approve", reviewed(office, plan_id)).json()["applied"] == [arjun["id"]]
        assert office.post(f"/api/vehicles/{car['id']}/return").status_code == 200
        assert not any(item["kind"] in ("breakdown", "breakdown-later")
                       for item in office.get("/api/attention").json())
        assert sorted(email.to[0] for email in mailoutbox[emails_before:]) == [
            "arjun@example.invalid", "kavya@example.invalid", "neha@example.invalid",
            "priya@example.invalid", "rohan@example.invalid",
        ]
