from rest_framework import serializers

from automation.models import ContactOutcome, RecoveryPlan
from common.serializers import RefSerializer
from instructors.serializers import InstructorSerializer
from notifications.models import Message
from scheduling.serializers import DayLessonSerializer, OptionSerializer


class ActionSerializer(serializers.Serializer):
    label = serializers.CharField()
    target = serializers.CharField()


class AttentionContextSerializer(serializers.Serializer):
    """What the item is about, so that a screen can open on it without reading any text."""

    subject = serializers.ChoiceField(
        choices=["recovery_plan", "unplaced_lesson", "learner", "enquiry", "instructor", "vehicle"]
    )
    subject_id = serializers.CharField()
    task = serializers.CharField(help_text="The task that resolves it, such as `renewal`.")
    date = serializers.DateField(allow_null=True, help_text="The first date it affects.")
    leave_id = serializers.CharField(allow_null=True)
    paper = serializers.CharField(allow_null=True, help_text="For a vehicle: which paper or service.")
    learner_id = serializers.CharField(allow_null=True)
    test_id = serializers.CharField(allow_null=True)
    waiting = serializers.BooleanField(help_text="A learner is waiting for a lesson right now.")
    contacts_needed = serializers.IntegerField(help_text="Learners that Office still has to call.")


class AttentionItemSerializer(serializers.Serializer):
    key = serializers.CharField()
    kind = serializers.CharField()
    urgency = serializers.ChoiceField(choices=["now", "soon"])
    title = serializers.CharField()
    detail = serializers.CharField()
    due_at = serializers.DateTimeField(allow_null=True)
    action = ActionSerializer()
    context = AttentionContextSerializer(allow_null=True)


class BreakdownReportedSerializer(serializers.Serializer):
    vehicle = RefSerializer()
    recovery_plan_id = serializers.CharField()
    affected_lessons = serializers.IntegerField()
    reported_by_you = serializers.BooleanField(
        help_text="False if someone else had reported it already."
    )


class LeaveRecordedSerializer(InstructorSerializer):
    recovery_plan_id = serializers.CharField(
        allow_null=True, help_text="The plan for today's lessons. Null if none needs a fix."
    )


class RecoveryCauseSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=RecoveryPlan.Cause.choices)
    title = serializers.CharField()
    vehicle = RefSerializer(allow_null=True, help_text="Null for an absence.")
    instructor = RefSerializer(allow_null=True, help_text="Null for a breakdown.")
    leave_id = serializers.CharField(allow_null=True)
    starts_at = serializers.DateTimeField(help_text="When it was reported, or the leave starts.")
    ends_at = serializers.DateTimeField(
        allow_null=True, help_text="When the vehicle returned to service, or the leave ends."
    )


class CallSerializer(serializers.Serializer):
    outcome = serializers.ChoiceField(choices=ContactOutcome.Outcome.choices)
    at = serializers.DateTimeField()
    by = serializers.CharField()


class UnreachedLearnerSerializer(serializers.Serializer):
    learner = RefSerializer()
    phone = serializers.CharField()


class WaitingLearnerSerializer(UnreachedLearnerSerializer):
    item_id = serializers.CharField()
    starts_at = serializers.DateTimeField()
    call = CallSerializer(allow_null=True, help_text="The latest call that Office recorded.")


class PlanContactSerializer(UnreachedLearnerSerializer):
    """The latest message to one learner. `sent` doesn't mean that they have read it."""

    message_id = serializers.CharField()
    email_status = serializers.ChoiceField(choices=Message.EmailStatus.choices)
    posted_at = serializers.DateTimeField()
    call = CallSerializer(allow_null=True, help_text="The latest call that Office recorded.")
    needs_call = serializers.BooleanField()


class ContactOutcomeSerializer(serializers.Serializer):
    message_id = serializers.IntegerField(min_value=1, required=False)
    waiting_item_id = serializers.IntegerField(min_value=1, required=False)
    outcome = serializers.ChoiceField(choices=ContactOutcome.Outcome.choices)

    def validate(self, attrs):
        if ("message_id" in attrs) == ("waiting_item_id" in attrs):
            raise serializers.ValidationError({"message_id": "Give a message or a waiting lesson."})
        return attrs


class IncidentSerializer(serializers.Serializer):
    id = serializers.CharField()
    vehicle = RefSerializer()
    reported_at = serializers.DateTimeField()
    state = serializers.ChoiceField(
        choices=["no_lessons", "awaiting_office", "partly_decided", "decided"]
    )
    affected = serializers.IntegerField()
    remaining = serializers.IntegerField(help_text="Lessons that Office has still to decide.")
    returned_at = serializers.DateTimeField(allow_null=True)


class TodayPreparedSerializer(serializers.Serializer):
    recovery_plan_id = serializers.CharField(
        allow_null=True, help_text="Null if no lessons are affected today."
    )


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
    now = serializers.DateTimeField()
    review_revision = serializers.CharField(
        help_text="Send it back when choosing or approving, so that only what was reviewed applies."
    )
    closed_at = serializers.DateTimeField(allow_null=True)
    waiting = WaitingLearnerSerializer(allow_null=True)
    unreached = UnreachedLearnerSerializer(many=True)
    contacts = PlanContactSerializer(many=True)
    items = RecoveryItemSerializer(many=True)


class ReviewedSerializer(serializers.Serializer):
    expected_review_revision = serializers.CharField(
        max_length=64, help_text="The plan's `review_revision` when Office reviewed it."
    )


class ChooseFixSerializer(ReviewedSerializer):
    chosen = serializers.IntegerField(min_value=0, help_text="Index into the item's options.")


class ApprovalSerializer(serializers.Serializer):
    """The ids of the plan's items, by what became of them."""

    applied = serializers.ListField(child=serializers.CharField())
    stale = serializers.ListField(
        child=serializers.CharField(),
        help_text="No longer possible, so not applied. They have new options to choose from.",
    )
    undecided = serializers.ListField(child=serializers.CharField())
