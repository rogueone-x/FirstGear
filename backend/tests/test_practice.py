from learning.models import PracticeAttempt, Question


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


def test_answer_feedback_does_not_submit_the_test(priya, rohan, office, log_in):
    client = log_in(priya)
    path = "/api/practice-test"
    test = client.get(path).json()
    bank = dict(Question.objects.values_list("text", "answer"))
    correct = [bank[question["text"]] for question in test["questions"]]
    wrong = (correct[0] + 1) % len(test["questions"][0]["options"])
    body = {"token": test["token"], "question_index": 0, "option_index": wrong}
    feedback_path = f"{path}/answer"

    assert log_in(office).post(feedback_path, body).status_code == 403
    assert log_in(rohan).post(feedback_path, body).json()["field"] == "token"
    assert client.post(feedback_path, {**body, "question_index": 10}).json()["field"] == (
        "question_index"
    )
    invalid_option = len(test["questions"][0]["options"])
    assert client.post(feedback_path, {**body, "option_index": invalid_option}).json()[
        "field"
    ] == "option_index"
    assert client.post(feedback_path, body).json() == {"correct_option": correct[0]}
    assert client.post(feedback_path, {**body, "option_index": correct[0]}).json() == {
        "correct_option": correct[0]
    }
    assert not PracticeAttempt.objects.filter(person_id=priya.person_id).exists()

    result = client.post(path, {"token": test["token"], "answers": [wrong, *correct[1:]]})
    assert result.json() == {"score": 9, "correct": correct, "passed": True, "theory_ready": False}
    assert client.post(feedback_path, body).status_code == 422
