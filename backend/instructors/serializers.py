from rest_framework import serializers

from common.serializers import RefSerializer
from scheduling.models import LessonKind, LessonStatus


class InstructorLessonSerializer(serializers.Serializer):
    id = serializers.CharField()
    learner = RefSerializer()
    vehicle = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    status = serializers.ChoiceField(choices=LessonStatus.choices)
    kind = serializers.ChoiceField(choices=LessonKind.choices)
    phone = serializers.CharField()
    pickup_address = serializers.CharField(allow_null=True)


class InstructorTodaySerializer(serializers.Serializer):
    date = serializers.DateField()
    now = serializers.DateTimeField()
    next_working_day = serializers.DateField(allow_null=True)
    lessons = InstructorLessonSerializer(many=True)
