from rest_framework import serializers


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


class LicenceSummarySerializer(serializers.Serializer):
    licence = LicenceSerializer(allow_null=True)
    has_licence_track = serializers.BooleanField()
    earliest_driving_test_on = serializers.DateField(allow_null=True)
    road_lessons_bookable = serializers.BooleanField()
    driving_test_eligible = serializers.BooleanField()
    days_until_expiry = serializers.IntegerField(allow_null=True)
    expiry_warning = serializers.ChoiceField(choices=["expiring", "expired"], allow_null=True)
    reminders = LicenceReminderSerializer(many=True)
