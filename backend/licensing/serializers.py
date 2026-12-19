from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from common.serializers import RefSerializer
from scheduling.models import LessonStatus


class LicenceInputSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["learners", "full"], default="learners")
    number = serializers.CharField(max_length=50)
    issued_on = serializers.DateField()
    expires_on = serializers.DateField(required=False)


class LicenceSerializer(serializers.Serializer):
    id = serializers.CharField()
    kind = serializers.ChoiceField(choices=["learners", "full"])
    number = serializers.CharField()
    issued_on = serializers.DateField()
    expires_on = serializers.DateField()


class LicenceReminderSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["eligible", "expiry", "expired"])
    due_on = serializers.DateField()
    sent_at = serializers.DateTimeField(allow_null=True)
    failed = serializers.BooleanField()


class TestResultSerializer(serializers.Serializer):
    result = serializers.ChoiceField(choices=["passed", "failed"])


class BookTestSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["learners", "driving"])
    starts_at = serializers.DateTimeField(required=False)
    test_on = serializers.DateField(required=False)
    result = serializers.ChoiceField(choices=["passed", "failed"], required=False)

    def validate(self, attrs):
        if attrs["kind"] == "driving":
            if "starts_at" not in attrs:
                raise serializers.ValidationError({"starts_at": "Enter the RTO appointment time."})
            for field in ("test_on", "result"):
                if field in attrs:
                    raise serializers.ValidationError({field: "Only enter the appointment time."})
        elif "test_on" not in attrs or "starts_at" in attrs:
            raise serializers.ValidationError({"test_on": "Enter the online test date only."})
        return attrs


class TestReservationSerializer(serializers.Serializer):
    id = serializers.CharField()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    instructor = RefSerializer()
    vehicle = RefSerializer()
    status = serializers.ChoiceField(choices=LessonStatus.choices)


class RTOTestSerializer(serializers.Serializer):
    id = serializers.CharField()
    kind = serializers.ChoiceField(choices=["learners", "driving"])
    test_on = serializers.DateField()
    attempt = serializers.IntegerField()
    result = serializers.ChoiceField(choices=["pending", "passed", "failed"])
    lesson = TestReservationSerializer(allow_null=True)
    reservation = serializers.SerializerMethodField(
        help_text="For a pending driving test: whether its car and instructor are still reserved."
    )

    @extend_schema_field(
        serializers.ChoiceField(
            choices=["none", "reserved", "replacement_pending", "cancelled"], allow_null=True
        )
    )
    def get_reservation(self, test):
        from licensing.rto import reservation

        return reservation(test)


class LicenceSummarySerializer(serializers.Serializer):
    licence = LicenceSerializer(allow_null=True)
    has_licence_track = serializers.BooleanField()
    earliest_driving_test_on = serializers.DateField(allow_null=True)
    road_lessons_bookable = serializers.BooleanField()
    driving_test_eligible = serializers.BooleanField()
    days_until_expiry = serializers.IntegerField(allow_null=True)
    expiry_warning = serializers.ChoiceField(choices=["expiring", "expired"], allow_null=True)
    reminders = LicenceReminderSerializer(many=True)


class LicenceDetailSerializer(LicenceSummarySerializer):
    now = serializers.DateTimeField()
    theory_ready = serializers.BooleanField(
        help_text="Has passed enough practice tests. It says nothing about the official online test."
    )
    tests = RTOTestSerializer(many=True)
