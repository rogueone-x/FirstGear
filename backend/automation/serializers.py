from rest_framework import serializers

from automation.models import RecoveryPlan
from common.serializers import RefSerializer
from instructors.serializers import InstructorSerializer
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


class LeaveRecordedSerializer(InstructorSerializer):
    recovery_plan_id = serializers.CharField(
        allow_null=True, help_text="The plan for today's lessons. Null if none needs a fix."
    )


class RecoveryCauseSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=RecoveryPlan.Cause.choices)
    title = serializers.CharField()
    vehicle = RefSerializer(allow_null=True, help_text="Null for an absence.")
    instructor = RefSerializer(allow_null=True, help_text="Null for a breakdown.")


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
    is_open = serializers.BooleanField(
        help_text="Still to fix: it hasn't moved, by hand or otherwise, been cancelled or taken place."
    )


class RecoveryPlanSerializer(serializers.Serializer):
    id = serializers.CharField()
    cause = RecoveryCauseSerializer()
    closed_at = serializers.DateTimeField(allow_null=True)
    waiting = WaitingLearnerSerializer(allow_null=True)
    unreached = WaitingLearnerSerializer(many=True)
    items = RecoveryItemSerializer(many=True)


class ChooseFixSerializer(serializers.Serializer):
    chosen = serializers.IntegerField(min_value=0, help_text="Index into the item's options.")


class ApprovalSerializer(serializers.Serializer):
    """The ids of the plan's items, by what became of them."""

    applied = serializers.ListField(child=serializers.CharField())
    stale = serializers.ListField(
        child=serializers.CharField(),
        help_text="No longer possible, so not applied. They have new options to choose from.",
    )
    undecided = serializers.ListField(child=serializers.CharField())
