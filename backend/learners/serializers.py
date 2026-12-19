from rest_framework import serializers

from learning.models import Level
from licensing.serializers import LicenceSummarySerializer


class SharedSkillSerializer(serializers.Serializer):
    name = serializers.CharField()
    rating = serializers.ChoiceField(choices=Level.choices)


class SharedProgressSerializer(serializers.Serializer):
    next_step = serializers.CharField()
    first_name = serializers.CharField()
    lessons_left = serializers.IntegerField()
    balance_due_paise = serializers.IntegerField()
    skills = SharedSkillSerializer(many=True)


class ShareLinkSerializer(serializers.Serializer):
    url = serializers.URLField()


class SharingSerializer(serializers.Serializer):
    url = serializers.URLField(allow_null=True)
    preview = SharedProgressSerializer()


class LearnerIdentitySerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()


class WeeklyAvailabilitySerializer(serializers.Serializer):
    weekday = serializers.IntegerField(min_value=0, max_value=6)
    from_time = serializers.TimeField(input_formats=["%H:%M", "%H:%M:%S"], format="%H:%M:%S")
    to_time = serializers.TimeField(input_formats=["%H:%M", "%H:%M:%S"], format="%H:%M:%S")
    kind = serializers.ChoiceField(choices=["prefer", "cant"])

    def validate(self, attrs):
        if attrs["from_time"] >= attrs["to_time"]:
            raise serializers.ValidationError({"to_time": "End time must be after start time."})
        return attrs


class ProfileInputSerializer(serializers.Serializer):
    pickup_address = serializers.CharField(allow_blank=True, max_length=1000)
    pickup_area = serializers.CharField(allow_blank=True, max_length=100, required=False)
    woman_instructor_must = serializers.BooleanField()
    availability = WeeklyAvailabilitySerializer(many=True, max_length=100)


class LessonNeedWarningSerializer(serializers.Serializer):
    lesson_id = serializers.CharField()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    reasons = serializers.ListField(child=serializers.ChoiceField(choices=[
        "LEARNER_AVAILABLE", "WOMAN_INSTRUCTOR", "PICKUP_CHANGED",
    ]))


class ProfileSerializer(LearnerIdentitySerializer, ProfileInputSerializer):
    pickup_area = serializers.CharField(allow_blank=True)
    lesson_warnings = LessonNeedWarningSerializer(many=True)


class NextStepSerializer(serializers.Serializer):
    title = serializers.CharField()
    detail = serializers.CharField()
    target = serializers.CharField()


class TracksSerializer(serializers.Serializer):
    training = serializers.CharField()
    licence = serializers.CharField()
    payment = serializers.CharField()


class SearchQuerySerializer(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True, max_length=100)


class DirectoryQuerySerializer(SearchQuerySerializer):
    learner_id = serializers.IntegerField(required=False, min_value=1)
    filter = serializers.ChoiceField(required=False, source="filter_by", choices=[
        "enquiries", "waiting_for_licence", "ready_for_test", "owes_money",
    ])


class SearchResultSerializer(LearnerIdentitySerializer):
    enrolled = serializers.BooleanField()


class LearnerListSerializer(LearnerIdentitySerializer):
    next_step = NextStepSerializer(allow_null=True)
    course = serializers.CharField(allow_null=True)
    wants = serializers.CharField(allow_blank=True, help_text="The kind of vehicle they asked about.")
    tracks = TracksSerializer()
    theory_ready = serializers.BooleanField()
    licence_dates = LicenceSummarySerializer()
