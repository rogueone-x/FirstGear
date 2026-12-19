from datetime import timedelta

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common import clock
from common.errors import ApiError, ErrorSerializer, not_allowed
from learners.models import Person
from scheduling import drafts, lessons, services
from scheduling.models import LessonStatus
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
    MoveLessonSerializer,
    OptionSerializer,
    SlotsQuerySerializer,
    SlotsSerializer,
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

    @extend_schema(parameters=[SlotsQuerySerializer], responses=SlotsSerializer)
    def get(self, request):
        query = SlotsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        asked = query.validated_data
        if request.user.role == Role.LEARNER and asked["learner_id"] != request.user.person_id:
            raise not_allowed()
        slots = services.free_times(
            asked["learner_id"],
            asked["from"],
            asked["to"],
            asked.get("replacing"),
            asked.get("near"),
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
        if request.user.role == Role.LEARNER and learner_id != request.user.person_id:
            raise not_allowed()
        try:
            lesson = lessons.book_course_lesson(
                learner_id, asked["instructor_id"], asked["vehicle_id"], asked["starts_at"]
            )
        except lessons.SlotTaken:
            day = max(asked["starts_at"], clock.now()).astimezone(IST).date()
            fresh = services.free_times(learner_id, day, day + timedelta(days=6))
            raise ApiError(
                409,
                "SLOT_TAKEN",
                "That time is no longer available.",
                options=OptionSerializer(fresh.options, many=True).data,
            ) from None
        return Response(LearnerLessonSerializer(lesson).data, status=201)


class MoveLessonView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(responses={200: SlotsSerializer, 409: ErrorSerializer, 422: ErrorSerializer})
    def get(self, request, lesson_id):
        learner_id = request.user.person_id if request.user.role == Role.LEARNER else None
        return Response(SlotsSerializer(lessons.move_options(lesson_id, learner_id=learner_id)).data)

    @extend_schema(
        request=MoveLessonSerializer,
        responses={200: LearnerLessonSerializer, 409: ErrorSerializer, 422: ErrorSerializer},
    )
    def post(self, request, lesson_id):
        data = MoveLessonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        learner_id = request.user.person_id if request.user.role == Role.LEARNER else None
        try:
            lesson = lessons.move_lesson(
                lesson_id, user=request.user, learner_id=learner_id, **data.validated_data,
            )
        except lessons.SlotTaken:
            fresh = lessons.move_options(
                lesson_id, learner_id=learner_id, near=data.validated_data["starts_at"],
            )
            raise ApiError(
                409,
                "SLOT_TAKEN",
                "That time is no longer available. Your current lesson is still booked.",
                options=OptionSerializer(fresh.options, many=True).data,
            ) from None
        return Response(LearnerLessonSerializer(lesson).data)


class CancelLessonView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(
        request=CancelLessonSerializer,
        responses={200: LessonCancelledSerializer, 409: ErrorSerializer, 422: ErrorSerializer},
    )
    def post(self, request, lesson_id):
        data = CancelLessonSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        lesson = lessons.cancel_lesson(
            lesson_id,
            learner_id=request.user.person_id if request.user.role == Role.LEARNER else None,
            **data.validated_data,
        )
        return Response(LessonCancelledSerializer(lesson).data)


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
        person, now = request.user.person, clock.now()
        home = {**lessons.learner_home(person, now), **drafts.home_draft(person, now)}
        return Response(LearnerHomeSerializer(home).data)
