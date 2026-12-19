from courses.models import Enrolment

from .test_monday_snapshot import client_for, demo_mode, demo_office, load_snapshot, mode  # noqa: F401


def test_checklists(demo_office, mailoutbox):  # noqa: F811
    client = load_snapshot(demo_office)
    for code, expected in [
        ("two-wheeler", {"road_signs": 1}), ("car-learner", {"theory": 3, "simulator": 4}),
        ("car-licence", {"theory": 3, "simulator": 4}), ("refresher", {}),
    ]:
        row = Enrolment.objects.filter(course__code=code).first()
        items = client.get(f"/api/learners/{row.person_id}/progress").json()["checklist"]
        assert {item["kind"]: item["total"] for item in items} == expected
    learner = client_for(client.post("/api/demo/login-as", {"email": "learner@example.com"}).json()["token"])
    path = f"/api/learners/{Enrolment.objects.get(person__name='Priya').person_id}/progress"
    item = client.get(path).json()["checklist"][1]
    url = f"/api/checklist/{item['id']}"
    assert learner.put(url, {"done": 2}).status_code == 403
    for count in (0, 4, 2):
        assert client.put(url, {"done": count}).json()["done"] == count
    for count in (-1, 5):
        response = client.put(url, {"done": count})
        assert response.status_code == 422 and response.json()["field"] == "done"
    assert learner.get(path).json()["checklist"][1] == {**item, "done": 2}
    assert not mailoutbox
