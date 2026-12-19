from rest_framework import serializers

from common.models import VehicleType
from common.serializers import RefSerializer
from learning.serializers import SkillLevelSerializer
from scheduling.models import LessonKind, LessonStatus


class InstructorLessonSerializer(serializers.Serializer):
    id = serializers.CharField()
    learner = RefSerializer()
    vehicle = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    status = serializers.ChoiceField(choices=LessonStatus.choices)
    kind = serializers.ChoiceField(choices=LessonKind.choices)
    changed_by_school = serializers.BooleanField()
    phone = serializers.CharField()
    pickup_address = serializers.CharField(allow_null=True)
    skills = SkillLevelSerializer(many=True)
    new_to_you = serializers.BooleanField()
    last_note = serializers.CharField(allow_null=True)


class InstructorTodaySerializer(serializers.Serializer):
    date = serializers.DateField()
    now = serializers.DateTimeField()
    next_working_day = serializers.DateField(allow_null=True)
    lessons = InstructorLessonSerializer(many=True)


class MonthQuerySerializer(serializers.Serializer):
    month = serializers.RegexField(r"^\d{4}-(0[1-9]|1[0-2])$", required=False)

    def validate_month(self, value):
        if value.startswith("0000") or value == "9999-12":
            raise serializers.ValidationError("Enter a valid month.")
        return value


class HoursLessonSerializer(serializers.Serializer):
    id = serializers.CharField()
    learner = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    minutes = serializers.IntegerField()


class InstructorHoursSerializer(serializers.Serializer):
    month = serializers.CharField()
    instructor = RefSerializer()
    hourly_rate_paise = serializers.IntegerField()
    completed_lessons = serializers.IntegerField()
    minutes = serializers.IntegerField()
    pay_paise = serializers.IntegerField()
    lessons = HoursLessonSerializer(many=True)


class OfficeHoursSerializer(serializers.Serializer):
    month = serializers.CharField()
    instructors = InstructorHoursSerializer(many=True)


class ShiftInputSerializer(serializers.Serializer):
    weekday = serializers.IntegerField(min_value=0, max_value=6)
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    break_start = serializers.TimeField(required=False, allow_null=True)
    break_end = serializers.TimeField(required=False, allow_null=True)

    def validate(self, data):
        if data["start_time"] >= data["end_time"]:
            raise serializers.ValidationError({"end_time": "End must be after start."})
        first, last = data.get("break_start"), data.get("break_end")
        if (first is None) != (last is None):
            raise serializers.ValidationError({
                "break_end" if first is not None else "break_start": "Give both break times."
            })
        if first is not None and not (data["start_time"] <= first < last <= data["end_time"]):
            raise serializers.ValidationError({"break_end": "Break must fit inside the shift."})
        return data


class InstructorInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=13, required=False, allow_blank=True)
    is_woman = serializers.BooleanField(required=False)
    vehicle_types = serializers.ListField(
        child=serializers.ChoiceField(choices=VehicleType.choices), allow_empty=True
    )
    hourly_rate_paise = serializers.IntegerField(min_value=0, required=False)
    shifts = ShiftInputSerializer(many=True)

    def validate_vehicle_types(self, types):
        if len(types) != len(set(types)):
            raise serializers.ValidationError("Choose each vehicle type once.")
        return types

    def validate_shifts(self, shifts):
        by_day = {}
        for index, shift in enumerate(shifts):
            for earlier in by_day.get(shift["weekday"], []):
                if shift["start_time"] < earlier["end_time"] and earlier["start_time"] < shift["end_time"]:
                    raise serializers.ValidationError({
                        index: {"start_time": "Shifts on the same day cannot overlap."}
                    })
            by_day.setdefault(shift["weekday"], []).append(shift)
        return shifts


class LeaveInputSerializer(serializers.Serializer):
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    reason = serializers.CharField(required=False, allow_blank=True)

    def validate(self, data):
        for field in ("starts_at", "ends_at"):
            raw = self.initial_data.get(field, "")
            if isinstance(raw, str) and not (raw.endswith("Z") or "+" in raw[10:] or "-" in raw[10:]):
                raise serializers.ValidationError({field: "Include a time zone offset."})
        if data["starts_at"] >= data["ends_at"]:
            raise serializers.ValidationError({"ends_at": "End must be after start."})
        return data


class ShiftSerializer(ShiftInputSerializer):
    id = serializers.CharField(read_only=True)


class LeaveSerializer(LeaveInputSerializer):
    id = serializers.CharField(read_only=True)


class AffectedLessonSerializer(serializers.Serializer):
    id = serializers.CharField()
    learner = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()


class InstructorSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()
    is_woman = serializers.BooleanField()
    vehicle_types = serializers.ListField(child=serializers.CharField())
    hourly_rate_paise = serializers.IntegerField()
    on_shift_now = serializers.BooleanField()
    todays_lessons = AffectedLessonSerializer(many=True)
    shifts = ShiftSerializer(many=True)
    leave = LeaveSerializer(many=True)
    affected_lessons = AffectedLessonSerializer(many=True)
