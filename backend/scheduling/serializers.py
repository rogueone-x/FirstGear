from datetime import timedelta

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from common.models import VehicleType
from common.serializers import OffsetDateTimeField, RefSerializer
from learners.serializers import NextStepSerializer, TracksSerializer
from learning.models import Level
from licensing.serializers import RTOTestSerializer
from notifications.serializers import BannerSerializer
from scheduling.engine import OVERRIDABLE, Need
from scheduling.models import LessonKind, LessonStatus


@extend_schema_field(str)
class IdField(serializers.IntegerField):
    pass


class SkillRatingInputSerializer(serializers.Serializer):
    skill_id = IdField(min_value=1, max_value=2**63 - 1)
    rating = serializers.ChoiceField(choices=Level.choices)


class CompleteLessonSerializer(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, max_length=10000)
    ratings = SkillRatingInputSerializer(many=True, required=False)


class LessonMarkedSerializer(serializers.Serializer):
    id = serializers.CharField()
    status = serializers.CharField()
    uses_lesson = serializers.BooleanField()


LONGEST_SEARCH = timedelta(days=14)  # A week either side of a day
BOOKABLE_KINDS = [LessonKind.COURSE, LessonKind.TRIAL, LessonKind.EXTRA]


class SlotsQuerySerializer(serializers.Serializer):
    learner_id = IdField()
    kind = serializers.ChoiceField(choices=BOOKABLE_KINDS, required=False, default=LessonKind.COURSE)
    vehicle_type = serializers.ChoiceField(
        choices=VehicleType.choices,
        required=False,
        help_text="For a trial: which kind. Required when the person wants to learn both.",
    )
    to = serializers.DateField(help_text="Included. At most 14 days after `from`.")
    replacing = IdField(required=False, help_text="The learner's lesson that is being moved.")
    near = OffsetDateTimeField(
        required=False,
        input_formats=["iso-8601"],
        help_text="Put the times closest to this one first, whatever times the learner prefers.",
    )

    def get_fields(self):
        # "from" is a Python keyword, so it can't be declared above.
        return {**super().get_fields(), "from": serializers.DateField()}

    def validate(self, asked):
        if asked["kind"] != LessonKind.COURSE and "replacing" in asked:
            raise serializers.ValidationError({"replacing": "Omit kind when moving a lesson."})
        if asked["kind"] != LessonKind.TRIAL and "vehicle_type" in asked:
            raise serializers.ValidationError({"vehicle_type": "Only a trial can choose this."})
        if asked["to"] < asked["from"]:
            raise serializers.ValidationError(
                {"to": "The end date can't be before the start date."}
            )
        if asked["to"] - asked["from"] > LONGEST_SEARCH:
            raise serializers.ValidationError({"to": "Choose dates no more than 14 days apart."})
        return asked


class OptionSerializer(serializers.Serializer):
    instructor = RefSerializer()
    vehicle = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    reason = serializers.CharField()


class NearMissSerializer(serializers.Serializer):
    instructor = RefSerializer()
    vehicle = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    breaks = serializers.ListField(
        child=serializers.ChoiceField(choices=[need.value for need in Need]),
        help_text="The Needs this slot would break.",
    )


class SlotsSerializer(serializers.Serializer):
    options = OptionSerializer(many=True, help_text="Best first.")
    closest = NearMissSerializer(many=True, help_text="Only when there are no options.")


class ChosenSlotSerializer(serializers.Serializer):
    instructor_id = IdField()
    vehicle_id = IdField()
    starts_at = serializers.DateTimeField()


class MoveOptionsQuerySerializer(serializers.Serializer):
    day = serializers.DateField(
        required=False, help_text="Office only: the day to look at. By default the lesson's own."
    )


class OfficeReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(
        required=False,
        max_length=500,
        help_text="Why the school is changing the lesson. Required from Office.",
    )


class MoveLessonSerializer(ChosenSlotSerializer, OfficeReasonSerializer):
    override = serializers.ListField(
        child=serializers.ChoiceField(choices=sorted(OVERRIDABLE)),
        required=False,
        help_text="Office only: Needs to break, once agreed with the learner.",
    )


class PlaceLessonSerializer(MoveLessonSerializer):
    reason = serializers.CharField(
        max_length=500, help_text="Why the school is placing the lesson. Kept in its records."
    )


class MoveOptionSerializer(OptionSerializer):
    breaks = serializers.ListField(
        child=serializers.ChoiceField(choices=sorted(OVERRIDABLE)),
        help_text="Needs that Office has to override to use this slot. Always empty for a learner.",
    )


class MoveOptionsSerializer(serializers.Serializer):
    options = MoveOptionSerializer(many=True, help_text="Best first.")


class BookLessonSerializer(ChosenSlotSerializer):
    kind = serializers.ChoiceField(choices=BOOKABLE_KINDS)
    learner_id = IdField()


class ChangedFromSerializer(serializers.Serializer):
    instructor = RefSerializer()
    vehicle = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()


class LearnerLessonSerializer(serializers.Serializer):
    id = serializers.CharField()
    kind = serializers.ChoiceField(choices=LessonKind.choices)
    status = serializers.ChoiceField(choices=LessonStatus.choices)
    learner = RefSerializer()
    instructor = RefSerializer()
    vehicle = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    pickup_address = serializers.CharField(allow_null=True)
    number = serializers.IntegerField(allow_null=True)
    can_move = serializers.BooleanField()
    can_cancel = serializers.BooleanField()
    cancel_uses_lesson = serializers.BooleanField()
    cancel_keeps_charge = serializers.BooleanField()
    changed_by_school = serializers.BooleanField()
    changed_from = ChangedFromSerializer(
        allow_null=True, help_text="Where it was before the school moved it. Null if it has moved again since."
    )


class CancelLessonSerializer(OfficeReasonSerializer):
    expected_keeps_charge = serializers.BooleanField(required=False)
    expected_uses_lesson = serializers.BooleanField(required=False)


class MovedLessonSerializer(LearnerLessonSerializer):
    call_phone = serializers.CharField(required=False)


class LessonCancelledSerializer(serializers.Serializer):
    call_phone = serializers.CharField(required=False)
    id = serializers.CharField()
    status = serializers.ChoiceField(
        choices=[LessonStatus.CANCELLED_BY_LEARNER, LessonStatus.CANCELLED_BY_SCHOOL]
    )
    uses_lesson = serializers.BooleanField()


class LearnerScheduleSerializer(serializers.Serializer):
    extra_price_paise = serializers.IntegerField(allow_null=True)
    upcoming = LearnerLessonSerializer(many=True)
    past = LearnerLessonSerializer(many=True)
    today = serializers.DateField()
    still_to_schedule = serializers.IntegerField(allow_null=True)


class LearnerHomeSerializer(serializers.Serializer):
    next_step = NextStepSerializer()
    tracks = TracksSerializer()
    next_lesson = LearnerLessonSerializer(allow_null=True)
    driving_test = RTOTestSerializer(allow_null=True, help_text="The latest attempt.")
    lessons_left = serializers.IntegerField()
    drafted_lessons = serializers.IntegerField()
    road_lesson_notice = serializers.CharField(allow_null=True)
    banners = BannerSerializer(many=True)


class DraftSerializer(serializers.Serializer):
    id = serializers.CharField(allow_null=True)
    learner = RefSerializer()
    status = serializers.ChoiceField(choices=["none", "ready", "lapsed", "accepted"])
    expires_at = serializers.DateTimeField(allow_null=True)
    today = serializers.DateField()
    lessons = LearnerLessonSerializer(many=True)
    still_to_schedule = serializers.IntegerField(allow_null=True)
    road_lesson_notice = serializers.CharField(allow_null=True)


class BrokenNeedSerializer(serializers.Serializer):
    need = serializers.ChoiceField(choices=[need.value for need in Need])
    text = serializers.CharField(help_text="In plain words, for Office to explain.")
    can_override = serializers.BooleanField(
        help_text="Whether Office may break it, once agreed with the learner."
    )


class PlacingOptionSerializer(serializers.Serializer):
    instructor = RefSerializer()
    vehicle = RefSerializer()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    breaks = BrokenNeedSerializer(many=True)
    can_choose = serializers.BooleanField(
        help_text="False if it breaks a Need that Office may not override. It is shown, not offered."
    )


class UnplacedLessonSerializer(serializers.Serializer):
    id = serializers.CharField()
    learner = RefSerializer()
    phone = serializers.CharField(help_text="To call the learner and agree a change.")
    ideal_day = serializers.DateField(help_text="Where even spacing would have put the lesson.")
    deadline = serializers.DateTimeField(help_text="When Office has to place it by.")
    draft_state = serializers.ChoiceField(
        choices=["held", "accepted"],
        help_text="Whether its learner still has the draft to accept, or the rest is confirmed.",
    )
    options = PlacingOptionSerializer(
        many=True, help_text="The closest slots, those Office may agree to first."
    )


class DraftBatchSerializer(serializers.Serializer):
    learner_ids = serializers.ListField(
        child=IdField(min_value=1, max_value=2**63 - 1), allow_empty=False,
    )

    def validate_learner_ids(self, ids):
        return list(dict.fromkeys(ids))


class AcceptDraftSerializer(serializers.Serializer):
    draft_id = IdField(min_value=1, max_value=2**63 - 1, required=False)


class DayQuerySerializer(serializers.Serializer):
    date = serializers.DateField(required=False)


class DayRefSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()


class DayIntervalSerializer(serializers.Serializer):
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()


class DayShiftSerializer(DayIntervalSerializer):
    breaks = DayIntervalSerializer(many=True)


class DayVehicleSerializer(DayRefSerializer):
    type = serializers.CharField()
    out_of_service = serializers.BooleanField()
    outages = DayIntervalSerializer(many=True)


class DayInstructorSerializer(DayRefSerializer):
    shifts = DayShiftSerializer(many=True)
    leave = DayIntervalSerializer(many=True)


class DayLessonSerializer(serializers.Serializer):
    id = serializers.CharField()
    learner = DayRefSerializer()
    instructor = DayRefSerializer()
    vehicle = DayRefSerializer()
    kind = serializers.CharField()
    status = serializers.CharField()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    pickup_starts_at = serializers.DateTimeField(allow_null=True)
    pickup_address = serializers.CharField(allow_null=True)
    note = serializers.CharField()


class DaySerializer(serializers.Serializer):
    date = serializers.DateField()
    now = serializers.DateTimeField()
    vehicles = DayVehicleSerializer(many=True)
    instructors = DayInstructorSerializer(many=True)
    lessons = DayLessonSerializer(many=True)
