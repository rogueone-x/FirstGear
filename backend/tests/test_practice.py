from learning.models import Question


def test_practice(priya, office, log_in, clock, mailoutbox):
    client = log_in(priya)
    school = log_in(office)
    path = "/api/practice-test"
    assert school.get(path).status_code == 403
    bank = dict(Question.objects.values_list("text", "answer"))
    for score, ready in [(7, False), (10, False), (6, False), (7, False), (7, False),
                         (7, True), (6, False)]:
        test = client.get(path).json()
        assert set(test) == {"token", "questions", "pass_mark"} and test["pass_mark"] == 7
        questions = test["questions"]
        assert len({q["text"] for q in questions}) == len(questions) == 10
        assert {q["topic"] for q in questions} == {"road_signs", "traffic_rules"}
        assert all(set(q) == {"topic", "text", "options"} for q in questions)
        correct = [bank[q["text"]] for q in questions]
        answers = [a if i < score else (a + 1) % 3 for i, a in enumerate(correct)]
        body = {"answers": answers, "token": test["token"]}
        assert client.post(path, {**body, "answers": [9]*10}, format="json").json()["field"] == "answers.0"
        assert client.post(path, body, format="json").json() == {
            "score": score, "correct": correct, "passed": score >= 7, "theory_ready": ready,
        }
        assert client.post(path, body, format="json").status_code == 422
        assert school.get("/api/learners").json()[0]["theory_ready"] is ready
    assert not mailoutbox
