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


class VehicleExpenseInputSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=("fuel", "repair", "insurance", "service"))
    amount_paise = serializers.IntegerField(min_value=1)
    spent_on = serializers.DateField()


class VehicleExpenseSerializer(VehicleExpenseInputSerializer):
    id = serializers.CharField()


class VehicleBreakdownSerializer(serializers.Serializer):
    id = serializers.CharField()
    reported_at = serializers.DateTimeField()
    note = serializers.CharField()
    returned_at = serializers.DateTimeField(allow_null=True)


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
    expenses = VehicleExpenseSerializer(many=True)
    breakdowns = VehicleBreakdownSerializer(many=True)
    cost_this_month_paise = serializers.IntegerField()
    breakdown_count = serializers.IntegerField()
