import uuid

from django.core.signing import BadSignature, Signer
from django.db import transaction

from common import clock
from common.errors import invalid
from config import school
from learners.models import Person
from learning.models import PracticeAttempt, Question

signer = Signer(salt="practice-test")


def theory_ready(person_id):
    latest = list(PracticeAttempt.objects.filter(person_id=person_id)
                  .order_by("-taken_at", "-pk").values_list("passed", flat=True)[:3])
    return latest == [True, True, True]


def start(person_id):
    questions = list(Question.objects.order_by("?")[:10])
    if len(questions) != 10:
        raise invalid("Practice tests are currently unavailable.")
    token = signer.sign_object([person_id, str(uuid.uuid4()), [q.pk for q in questions]])
    return {"token": token, "questions": questions, "pass_mark": school.PRACTICE_PASS_MARK}


def _test_details(person_id, token):
    try:
        owner, test_id, ids = signer.unsign_object(token)
    except BadSignature:
        raise invalid("Start a new test.", "token") from None
    if owner != person_id or len(ids) != 10:
        raise invalid("Start a new test.", "token")
    return test_id, ids


def check_answer(person_id, token, question_index, option_index):
    test_id, ids = _test_details(person_id, token)
    question = Question.objects.filter(pk=ids[question_index]).first()
    if question is None or PracticeAttempt.objects.filter(test_id=test_id).exists():
        raise invalid("Start a new test.", "token")
    if not 0 <= option_index < len(question.options):
        raise invalid("Choose a listed option.", "option_index")
    return {"correct_option": question.answer}


@transaction.atomic
def submit(person_id, token, answers):
    test_id, ids = _test_details(person_id, token)
    Person.objects.select_for_update().get(pk=person_id)
    questions = Question.objects.in_bulk(ids)
    if len(questions) != 10 or PracticeAttempt.objects.filter(test_id=test_id).exists():
        raise invalid("Start a new test.", "token")
    correct = []
    for index, pk in enumerate(ids):
        question = questions[pk]
        if not 0 <= answers[index] < len(question.options):
            raise invalid("Choose a listed option.", f"answers.{index}")
        correct.append(question.answer)
    score = sum(a == b for a, b in zip(answers, correct, strict=True))
    passed = score >= school.PRACTICE_PASS_MARK
    PracticeAttempt.objects.create(person_id=person_id, test_id=test_id, score=score,
                                   passed=passed, taken_at=clock.now())
    return {"score": score, "passed": passed, "correct": correct, "theory_ready": theory_ready(person_id)}
