from django.utils.timezone import is_naive
from rest_framework import serializers


class RefSerializer(serializers.Serializer):
    """A person, instructor or vehicle, as other records refer to it."""

    id = serializers.CharField()
    name = serializers.CharField()


class OffsetDateTimeField(serializers.DateTimeField):
    def enforce_timezone(self, value):
        if is_naive(value):
            raise serializers.ValidationError("Include a time zone offset.")
        return super().enforce_timezone(value)
