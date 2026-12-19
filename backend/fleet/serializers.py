from rest_framework import serializers

from common.models import VehicleType
from common.serializers import OffsetDateTimeField, RefSerializer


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


class AffectedVehicleLessonSerializer(VehicleLessonSerializer):
    reasons = serializers.ListField(
        child=serializers.ChoiceField(choices=["out_of_service", "insurance", "rc", "puc", "permit"]),
        help_text="Why the vehicle can't take it: it is out, or that paper has run out by then.",
    )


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
    recovery_plan_id = serializers.CharField(allow_null=True)


class FineLessonSerializer(VehicleLessonSerializer):
    pickup_starts_at = serializers.DateTimeField(allow_null=True)


class FineInputSerializer(serializers.Serializer):
    vehicle_id = serializers.IntegerField(min_value=1)
    happened_at = OffsetDateTimeField()
    amount_paise = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(allow_blank=False)


class FineConfirmSerializer(serializers.Serializer):
    lesson_id = serializers.IntegerField(min_value=1, required=False)
    responsible_note = serializers.CharField(required=False, allow_blank=False, trim_whitespace=True)

    def validate(self, attrs):
        if ("lesson_id" in attrs) == ("responsible_note" in attrs):
            raise serializers.ValidationError({
                "lesson_id": "Choose a lesson or enter who had the vehicle."
            })
        return attrs


class FineSerializer(serializers.Serializer):
    id = serializers.CharField()
    vehicle = RefSerializer()
    happened_at = serializers.DateTimeField()
    amount_paise = serializers.IntegerField()
    reason = serializers.CharField()
    suggested_lesson = FineLessonSerializer(allow_null=True)
    lesson = FineLessonSerializer(allow_null=True)
    responsible_note = serializers.CharField()
    confirmed_at = serializers.DateTimeField(allow_null=True)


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
    affected_lessons = AffectedVehicleLessonSerializer(many=True)
    expenses = VehicleExpenseSerializer(many=True)
    breakdowns = VehicleBreakdownSerializer(many=True)
    cost_this_month_paise = serializers.IntegerField()
    breakdown_count = serializers.IntegerField()
    fines = FineSerializer(many=True)
