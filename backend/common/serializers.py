from rest_framework import serializers


class RefSerializer(serializers.Serializer):
    """A person, instructor or vehicle, as other records refer to it."""

    id = serializers.CharField()
    name = serializers.CharField()
