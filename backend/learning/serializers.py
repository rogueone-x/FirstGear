from rest_framework import serializers

from common.models import VehicleType
from learning.models import Level


class SkillLevelSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    vehicle_type = serializers.ChoiceField(choices=VehicleType.choices)
    rating = serializers.ChoiceField(choices=Level.choices, allow_null=True)


class LessonNoteSerializer(serializers.Serializer):
    instructor = serializers.CharField()
    starts_at = serializers.DateTimeField()
    note = serializers.CharField()


class ChecklistCountSerializer(serializers.Serializer):
    done = serializers.IntegerField(min_value=0)


class ChecklistItemSerializer(ChecklistCountSerializer):
    id = serializers.CharField()
    kind = serializers.CharField()
    total = serializers.IntegerField()


class ProgressSerializer(serializers.Serializer):
    checklist = ChecklistItemSerializer(many=True)
    skills = SkillLevelSerializer(many=True)
    notes = LessonNoteSerializer(many=True)
