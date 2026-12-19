from rest_framework import serializers

from licensing.serializers import LicenceSummarySerializer


class ProfileSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()


class LearnerListSerializer(ProfileSerializer):
    licence_dates = LicenceSummarySerializer()
