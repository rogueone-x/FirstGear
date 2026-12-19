from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction

from fleet.models import Vehicle
from instructors.models import Instructor
from learners.models import Person
from scheduling.models import Lesson, LessonKind, LessonStatus

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def lesson_pair(clock):
    def create_pair(shared=None, *, pickup=True, status=LessonStatus.CONFIRMED):
        first = {}
        second = {}
        for index, resources in enumerate((first, second), start=1):
            resources.update(
                person=Person.objects.create(name=f"Learner {index}", phone=f"+91000000001{index}"),
                instructor=Instructor.objects.create(name=f"Instructor {index}"),
                vehicle=Vehicle.objects.create(
                    name=f"Car {index}", model="Demo", registration=f"DEMO {index}", type="car"
                ),
            )
        if shared:
            second[shared] = first[shared]

        start = clock.now()
        between = start + timedelta(minutes=45)
        one = Lesson.objects.create(
            **first, kind=LessonKind.TRIAL, status=status, starts_at=start, ends_at=between
        )
        options = {
            **second,
            "kind": LessonKind.TRIAL,
            "status": LessonStatus.CONFIRMED,
            "starts_at": between,
            "ends_at": between + timedelta(minutes=45),
            "has_pickup": pickup,
        }
        return one, options

    return create_pair


@pytest.mark.parametrize("resource", ["instructor", "vehicle", "person"])
def test_database_refuses_buffer_overlap_for_each_resource(lesson_pair, resource):
    _, options = lesson_pair(shared=resource)
    with pytest.raises(IntegrityError) as error, transaction.atomic():
        Lesson.objects.create(**options)
    assert error.value.__cause__.diag.constraint_name == f"no_{resource}_overlap"
    assert Lesson.objects.count() == 1


def test_adjacent_lessons_without_pickup_do_not_overlap(lesson_pair):
    first, options = lesson_pair(shared="instructor", pickup=False)
    second = Lesson.objects.create(**options)
    assert first.busy.upper == second.busy.lower
    assert not first.busy.upper_inc


def test_cancelled_lessons_do_not_occupy_a_slot(lesson_pair):
    _, options = lesson_pair(shared="vehicle", status=LessonStatus.CANCELLED_BY_SCHOOL)
    Lesson.objects.create(**options)
    assert Lesson.objects.count() == 2


def test_two_lessons_can_swap_vehicles_in_one_transaction(lesson_pair):
    one, options = lesson_pair()
    two = Lesson.objects.create(**{**options, "starts_at": one.starts_at, "ends_at": one.ends_at})
    with transaction.atomic():
        Lesson.objects.filter(pk=one.pk).update(vehicle=two.vehicle)
        Lesson.objects.filter(pk=two.pk).update(vehicle=one.vehicle)
    assert Lesson.objects.get(pk=one.pk).vehicle_id == two.vehicle_id
    assert Lesson.objects.get(pk=two.pk).vehicle_id == one.vehicle_id
