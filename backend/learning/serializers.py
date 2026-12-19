from rest_framework import serializers

from common.models import VehicleType
from learners.serializers import SharingSerializer
from learning.models import Level


class QuestionSerializer(serializers.Serializer):
    topic = serializers.CharField()
    text = serializers.CharField()
    options = serializers.ListField(child=serializers.CharField())


class PracticeTestSerializer(serializers.Serializer):
    token = serializers.CharField()
    questions = QuestionSerializer(many=True)
    pass_mark = serializers.IntegerField()


class PracticeAnswerSerializer(serializers.Serializer):
    token = serializers.CharField()
    question_index = serializers.IntegerField(min_value=0, max_value=9)
    option_index = serializers.IntegerField(min_value=0)


class PracticeFeedbackSerializer(serializers.Serializer):
    correct_option = serializers.IntegerField()


class SubmissionSerializer(serializers.Serializer):
    token = serializers.CharField()
    answers = serializers.ListField(child=serializers.IntegerField(), min_length=10, max_length=10)


class PracticeResultSerializer(serializers.Serializer):
    score = serializers.IntegerField()
    passed = serializers.BooleanField()
    correct = serializers.ListField(child=serializers.IntegerField())
    theory_ready = serializers.BooleanField()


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


class DrivingStatusSerializer(serializers.Serializer):
    suggested = serializers.BooleanField()
    can_change = serializers.BooleanField()
    confirmed_by = serializers.CharField(allow_null=True)
    confirmed_at = serializers.DateTimeField(allow_null=True)


class ConfirmDrivingSerializer(serializers.Serializer):
    confirmed = serializers.BooleanField()


class ProgressSerializer(serializers.Serializer):
    sharing = SharingSerializer(required=False)
    test_ready = DrivingStatusSerializer(allow_null=True)
    checklist = ChecklistItemSerializer(many=True)
    skills = SkillLevelSerializer(many=True)
    notes = LessonNoteSerializer(many=True)
