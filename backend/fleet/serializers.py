from rest_framework import serializers

from common.models import VehicleType
from common.serializers import RefSerializer


class DueDatesSerializer(serializers.Serializer):
    insurance = serializers.DateField(required=False)
    rc = serializers.DateField(required=False)
    puc = serializers.DateField(required=False)
    permit = serializers.DateField(required=False)
    service = serializers.DateField(required=False)


class VehicleInputSerializer(serializers.Serializer):
    due_dates = DueDatesSerializer()

    def validate_due_dates(self, dates):
        if not dates:
            raise serializers.ValidationError("Provide a date for each paper or service being renewed.")
        return dates


class VehicleLessonSerializer(serializers.Serializer):
    id = serializers.CharField()
    learner = RefSerializer()
    instructor = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()


class VehicleSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    type = serializers.ChoiceField(choices=VehicleType.choices)
    model = serializers.CharField()
    registration = serializers.CharField()
    due_dates = DueDatesSerializer()
    out_of_service = serializers.BooleanField()
    next_due = serializers.DateField(allow_null=True)
    lessons = VehicleLessonSerializer(many=True)
