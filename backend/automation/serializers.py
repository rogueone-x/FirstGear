from rest_framework import serializers


class ActionSerializer(serializers.Serializer):
    label = serializers.CharField()
    target = serializers.CharField()


class AttentionItemSerializer(serializers.Serializer):
    key = serializers.CharField()
    kind = serializers.CharField()
    urgency = serializers.ChoiceField(choices=["now", "soon"])
    title = serializers.CharField()
    detail = serializers.CharField()
    due_at = serializers.DateTimeField(allow_null=True)
    action = ActionSerializer()
