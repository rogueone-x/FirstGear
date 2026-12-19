from rest_framework import serializers

from accounts.models import Role
from common.serializers import RefSerializer


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)


class LoggedInSerializer(serializers.Serializer):
    token = serializers.CharField()
    role = serializers.ChoiceField(choices=Role.choices)


class MeSerializer(serializers.Serializer):
    id = serializers.CharField()
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=Role.choices)
    learner = RefSerializer(source="person", allow_null=True)
    instructor = RefSerializer(allow_null=True)
