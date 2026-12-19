from config.school import EXTRA_LESSON_PAISE
from finance.models import Charge


def charge_extra(lesson):
    Charge.objects.get_or_create(lesson=lesson, defaults={
        "person": lesson.person, "kind": Charge.Kind.EXTRA_LESSON,
        "description": "Extra Lesson", "amount_paise": EXTRA_LESSON_PAISE,
    })


def remove_extra(lesson):
    Charge.objects.filter(lesson=lesson, kind=Charge.Kind.EXTRA_LESSON).delete()
