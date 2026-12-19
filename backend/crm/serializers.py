from rest_framework import serializers

from common.models import VehicleType
from learners.models import Person
from scheduling.serializers import LearnerLessonSerializer


class EnquiryInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=32)
    email = serializers.EmailField(required=False, allow_blank=True)
    source = serializers.ChoiceField(choices=["call", "walk_in", "whatsapp"])
    wants = serializers.ChoiceField(choices=VehicleType.choices)
    self_reported_licence_status = serializers.ChoiceField(
        choices=[
            choice
            for choice in Person.ReportedLicenceStatus.choices
            if choice[0] != Person.ReportedLicenceStatus.UNKNOWN
        ]
    )
    pickup_address = serializers.CharField(required=False, allow_blank=True)


class FollowUpInputSerializer(serializers.Serializer):
    note = serializers.CharField()


class FollowUpUserSerializer(serializers.Serializer):
    id = serializers.CharField()
    email = serializers.EmailField()


class FollowUpSerializer(serializers.Serializer):
    id = serializers.CharField()
    note = serializers.CharField()
    by = FollowUpUserSerializer()
    created_at = serializers.DateTimeField()


class EnquirySerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()
    email = serializers.CharField(allow_blank=True)
    source = serializers.CharField(allow_blank=True)
    wants = serializers.CharField(allow_blank=True)
    self_reported_licence_status = serializers.ChoiceField(
        choices=Person.ReportedLicenceStatus.choices
    )
    pickup_address = serializers.CharField(allow_blank=True)
    is_enquiry = serializers.BooleanField()
    has_full_licence = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    follow_ups = FollowUpSerializer(many=True)
    today = serializers.DateField()
    trial_lesson = LearnerLessonSerializer(allow_null=True)
