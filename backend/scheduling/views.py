from datetime import timedelta

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common import clock
from common.errors import ApiError, ErrorSerializer, invalid, not_allowed
from learners import journey
from learners.models import Person
from notifications.services import call_if_unreached, unseen_banners
from scheduling import drafts, lessons, services, unplaced
from scheduling.models import LessonKind, LessonStatus
from scheduling.serializers import (
    AcceptDraftSerializer,
    BookLessonSerializer,
    CancelLessonSerializer,
    CompleteLessonSerializer,
    DayQuerySerializer,
    DaySerializer,
    DraftBatchSerializer,
    DraftSerializer,
    LearnerHomeSerializer,
    LearnerLessonSerializer,
    LearnerScheduleSerializer,
    LessonCancelledSerializer,
    LessonMarkedSerializer,
    MovedLessonSerializer,
    MoveLessonSerializer,
    MoveOptionSerializer,
    MoveOptionsQuerySerializer,
    MoveOptionsSerializer,
    OptionSerializer,
    PlaceLessonSerializer,
    PlacingOptionSerializer,
    SlotsQuerySerializer,
    SlotsSerializer,
    UnplacedLessonSerializer,
)
from scheduling.services import IST, day_board


class CompleteLessonView(APIView):
    permission_classes = [only(Role.INSTRUCTOR)]

    @extend_schema(request=CompleteLessonSerializer, responses=LessonMarkedSerializer)
    def post(self, request, lesson_id):
        data = CompleteLessonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        lesson = services.mark_lesson(
            lesson_id,
            request.user.instructor_id,
            LessonStatus.COMPLETED,
            data.validated_data.get("note"),
            ratings=data.validated_data.get("ratings", []),
        )
        return Response(LessonMarkedSerializer(lesson).data)


class NoShowLessonView(APIView):
    permission_classes = [only(Role.INSTRUCTOR)]

    @extend_schema(request=None, responses=LessonMarkedSerializer)
    def post(self, request, lesson_id):
        lesson = services.mark_lesson(lesson_id, request.user.instructor_id, LessonStatus.NO_SHOW)
        return Response(LessonMarkedSerializer(lesson).data)


class DayView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(parameters=[DayQuerySerializer], responses=DaySerializer)
    def get(self, request):
        query = DayQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        now = clock.now()
        date = query.validated_data.get("date", now.astimezone(IST).date())
        return Response(DaySerializer(day_board(date, now)).data)


class SlotsView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(
        parameters=[SlotsQuerySerializer], responses={200: SlotsSerializer, 409: ErrorSerializer}
    )
    def get(self, request):
        query = SlotsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        asked = query.validated_data
        if request.user.role == Role.LEARNER and (
            asked["kind"] == LessonKind.TRIAL or asked["learner_id"] != request.user.person_id
        ):
            raise not_allowed()
        slots = services.free_times(
            asked["learner_id"],
            asked["from"],
            asked["to"],
            asked.get("replacing"),
            asked.get("near"),
            kind=asked["kind"],
            vehicle_type=asked.get("vehicle_type"),
        )
        return Response(SlotsSerializer(slots).data)


class BookLessonView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(
        request=BookLessonSerializer, responses={201: LearnerLessonSerializer, 409: ErrorSerializer}
    )
    def post(self, request):
        data = BookLessonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        asked = data.validated_data
        learner_id = asked["learner_id"]
        kind = asked["kind"]
        if request.user.role == Role.LEARNER and (
            kind == LessonKind.TRIAL or learner_id != request.user.person_id
        ):
            raise not_allowed()
        try:
            lesson = lessons.book_lesson(
                learner_id, asked["instructor_id"], asked["vehicle_id"], asked["starts_at"], kind
            )
        except lessons.SlotTaken:
            day = max(asked["starts_at"], clock.now()).astimezone(IST).date()
            trial_type = None
            if kind == LessonKind.TRIAL:
                person = get_object_or_404(Person, pk=learner_id)
                trial_type = services.chosen_trial_type(person, asked["vehicle_id"])
            fresh = services.free_times(
                learner_id, day, day + timedelta(days=6), kind=kind, vehicle_type=trial_type
            )
            raise ApiError(
                409,
                "SLOT_TAKEN",
                "That time is no longer available.",
                options=OptionSerializer(fresh.options, many=True).data,
            ) from None
        return Response(LearnerLessonSerializer(lesson).data, status=201)


def _asking_learner(request):
    """Whose lesson it has to be. None for Office, who may change anyone's."""
    return request.user.person_id if request.user.role == Role.LEARNER else None


class MoveLessonView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(
        parameters=[MoveOptionsQuerySerializer],
        responses={200: MoveOptionsSerializer, 409: ErrorSerializer, 422: ErrorSerializer},
    )
    def get(self, request, lesson_id):
        query = MoveOptionsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        learner_id = _asking_learner(request)
        if learner_id is None:
            slots = lessons.office_move_options(lesson_id, query.validated_data.get("day"))
        else:
            slots = lessons.move_options(lesson_id, learner_id=learner_id)
        return Response(MoveOptionsSerializer(slots).data)

    @extend_schema(
        request=MoveLessonSerializer,
        responses={200: MovedLessonSerializer, 409: ErrorSerializer, 422: ErrorSerializer},
    )
    def post(self, request, lesson_id):
        data = MoveLessonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        asked = data.validated_data
        learner_id = _asking_learner(request)
        if learner_id is None:
            _require_reason(asked)
        try:
            lesson, message = lessons.move_lesson(
                lesson_id, user=request.user, learner_id=learner_id, **asked
            )
        except lessons.SlotTaken:
            if learner_id is None:
                day = asked["starts_at"].astimezone(IST).date()
                fresh = lessons.office_move_options(lesson_id, day)
            else:
                fresh = lessons.move_options(
                    lesson_id, learner_id=learner_id, near=asked["starts_at"]
                )
            raise ApiError(
                409,
                "SLOT_TAKEN",
                "That time is no longer available. Your current lesson is still booked."
                if learner_id
                else "That slot is no longer available. The lesson hasn't moved.",
                options=MoveOptionSerializer(fresh.options, many=True).data,
            ) from None
        return _change_response(MovedLessonSerializer(lesson), message)


def _change_response(serializer, message):
    data = serializer.data
    if phone := call_if_unreached(message):
        data["call_phone"] = phone
    return Response(data)


def _require_reason(asked):
    if not asked.get("reason"):
        raise invalid("Say why the school is changing this lesson.", field="reason")


class CancelLessonView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(
        request=CancelLessonSerializer,
        responses={200: LessonCancelledSerializer, 409: ErrorSerializer, 422: ErrorSerializer},
    )
    def post(self, request, lesson_id):
        data = CancelLessonSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        learner_id = _asking_learner(request)
        if learner_id is None:
            _require_reason(data.validated_data)
        lesson, message = lessons.cancel_lesson(
            lesson_id,
            learner_id=learner_id,
            user=request.user,
            **data.validated_data,
        )
        return _change_response(LessonCancelledSerializer(lesson), message)


class DraftView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(responses=DraftSerializer)
    def get(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        return Response(DraftSerializer(drafts.draft_data(person, clock.now())).data)


class AcceptDraftView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(request=AcceptDraftSerializer, responses={200: DraftSerializer, 409: ErrorSerializer})
    def post(self, request, learner_id):
        data = AcceptDraftSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(DraftSerializer(drafts.accept(learner_id, **data.validated_data)).data)


class DraftBatchView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=DraftBatchSerializer, responses=DraftSerializer(many=True))
    def post(self, request):
        data = DraftBatchSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        schedules = drafts.draft_batch(data.validated_data["learner_ids"])
        return Response(DraftSerializer(schedules, many=True).data)


class UnplacedLessonView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=UnplacedLessonSerializer)
    def get(self, request, unplaced_id):
        return Response(UnplacedLessonSerializer(unplaced.details(unplaced_id, clock.now())).data)


class PlaceUnplacedLessonView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=PlaceLessonSerializer,
        responses={201: LearnerLessonSerializer, 409: ErrorSerializer, 422: ErrorSerializer},
    )
    def post(self, request, unplaced_id):
        data = PlaceLessonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            lesson = unplaced.place(unplaced_id, user=request.user, **data.validated_data)
        except lessons.SlotTaken:
            fresh = unplaced.details(unplaced_id, clock.now())["options"]
            raise ApiError(
                409,
                "SLOT_TAKEN",
                "That slot is no longer available. The lesson hasn't been placed.",
                options=PlacingOptionSerializer(fresh, many=True).data,
            ) from None
        return Response(LearnerLessonSerializer(lesson).data, status=201)


class LearnerScheduleView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(responses=LearnerScheduleSerializer)
    def get(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        schedule = lessons.learner_schedule(person, clock.now())
        return Response(LearnerScheduleSerializer(schedule).data)


class LearnerHomeView(APIView):
    permission_classes = [only(Role.LEARNER)]

    @extend_schema(responses=LearnerHomeSerializer)
    def get(self, request):
        person = request.user.person
        home = journey.home(person)
        home["banners"] = unseen_banners(person)
        return Response(LearnerHomeSerializer(home).data)
