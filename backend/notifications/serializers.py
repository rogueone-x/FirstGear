from rest_framework import serializers


class BannerSerializer(serializers.Serializer):
    id = serializers.CharField()
    text = serializers.CharField(source="body")
    kind = serializers.CharField()
    created_at = serializers.DateTimeField()
    lesson_id = serializers.CharField(allow_null=True)
