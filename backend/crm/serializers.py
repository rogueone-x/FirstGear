from rest_framework import serializers

from common.models import VehicleWanted
from learners.models import Person
from scheduling.serializers import LearnerLessonSerializer

REPORTED_LICENCES = [
    choice
    for choice in Person.ReportedLicenceStatus.choices
    if choice[0] != Person.ReportedLicenceStatus.UNKNOWN
]


class EnquiryInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=32)
    email = serializers.EmailField(required=False, allow_blank=True)
    source = serializers.ChoiceField(choices=["call", "walk_in", "whatsapp"])
    wants = serializers.ChoiceField(choices=VehicleWanted.choices)
    self_reported_licence_status = serializers.ChoiceField(choices=REPORTED_LICENCES)
    pickup_address = serializers.CharField(required=False, allow_blank=True)


class JoinInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=32)
    email = serializers.EmailField(required=False, allow_blank=True, max_length=254)
    wants = serializers.ChoiceField(choices=VehicleWanted.choices)
    self_reported_licence_status = serializers.ChoiceField(choices=REPORTED_LICENCES)
    homepage = serializers.CharField(
        required=False, allow_blank=True, help_text="Hidden from people. Only bots fill it in."
    )


class HandleRepeatInputSerializer(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, default="")


class RepeatEnquirySerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    email = serializers.CharField(allow_blank=True)
    wants = serializers.ChoiceField(choices=VehicleWanted.choices)
    self_reported_licence_status = serializers.ChoiceField(
        choices=Person.ReportedLicenceStatus.choices
    )
    created_at = serializers.DateTimeField(help_text="When they began waiting for an answer.")
    handled_at = serializers.DateTimeField(allow_null=True)
    handled_by = serializers.EmailField(allow_null=True)
    note = serializers.CharField(allow_blank=True)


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
    repeats = RepeatEnquirySerializer(many=True)
    today = serializers.DateField()
    trial_lesson = LearnerLessonSerializer(allow_null=True)
