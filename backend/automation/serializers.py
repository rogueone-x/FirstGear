from rest_framework import serializers

from automation.models import RecoveryPlan
from common.serializers import RefSerializer
from scheduling.serializers import DayLessonSerializer, OptionSerializer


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


class BreakdownReportedSerializer(serializers.Serializer):
    vehicle = RefSerializer()
    recovery_plan_id = serializers.CharField()
    affected_lessons = serializers.IntegerField()


class RecoveryCauseSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=RecoveryPlan.Cause.choices)
    title = serializers.CharField()
    vehicle = RefSerializer()


class WaitingLearnerSerializer(serializers.Serializer):
    learner = RefSerializer()
    phone = serializers.CharField()


class RecoveryItemSerializer(serializers.Serializer):
    id = serializers.CharField()
    lesson = DayLessonSerializer()
    options = OptionSerializer(many=True, help_text="Best first.")
    chosen = serializers.IntegerField(
        allow_null=True, help_text="Index into options. Null when Office must decide."
    )
    decision_reason = serializers.CharField(allow_null=True)
    told = serializers.BooleanField()


class RecoveryPlanSerializer(serializers.Serializer):
    id = serializers.CharField()
    cause = RecoveryCauseSerializer()
    closed_at = serializers.DateTimeField(allow_null=True)
    waiting = WaitingLearnerSerializer(allow_null=True)
    items = RecoveryItemSerializer(many=True)
