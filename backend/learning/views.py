from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common.errors import not_allowed
from learners.models import Person
from learners.sharing import sharing
from learning import checklist, practice, readiness
from learning.serializers import (
    ChecklistCountSerializer,
    ChecklistItemSerializer,
    ConfirmDrivingSerializer,
    PracticeAnswerSerializer,
    PracticeFeedbackSerializer,
    PracticeResultSerializer,
    PracticeTestSerializer,
    ProgressSerializer,
    SubmissionSerializer,
)
from learning.services import progress
from scheduling.models import Lesson, LessonStatus


class PracticeView(APIView):
    permission_classes = [only(Role.LEARNER)]

    @extend_schema(responses=PracticeTestSerializer)
    def get(self, request):
        return Response(PracticeTestSerializer(practice.start(request.user.person_id)).data)

    @extend_schema(request=SubmissionSerializer, responses=PracticeResultSerializer)
    def post(self, request):
        form = SubmissionSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        result = practice.submit(request.user.person_id, **form.validated_data)
        return Response(PracticeResultSerializer(result).data)


class PracticeAnswerView(APIView):
    permission_classes = [only(Role.LEARNER)]

    @extend_schema(request=PracticeAnswerSerializer, responses=PracticeFeedbackSerializer)
    def post(self, request):
        form = PracticeAnswerSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        feedback = practice.check_answer(request.user.person_id, **form.validated_data)
        return Response(PracticeFeedbackSerializer(feedback).data)


class ChecklistView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=ChecklistCountSerializer, responses=ChecklistItemSerializer)
    def put(self, request, item_id):
        form = ChecklistCountSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(ChecklistItemSerializer(checklist.update(item_id, **form.validated_data)).data)


class DrivingReadinessView(APIView):
    permission_classes = [only(Role.INSTRUCTOR)]

    @extend_schema(request=ConfirmDrivingSerializer, responses={204: None})
    def post(self, request, learner_id):
        form = ConfirmDrivingSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        readiness.set_ready(learner_id, request.user.instructor_id, **form.validated_data)
        return Response(status=204)


class ProgressView(APIView):
    permission_classes = [only(Role.LEARNER, Role.INSTRUCTOR, Role.OFFICE)]

    @extend_schema(responses=ProgressSerializer)
    def get(self, request, learner_id):
        if (
            request.user.role == Role.INSTRUCTOR
            and not Lesson.objects.filter(
                person_id=learner_id,
                instructor_id=request.user.instructor_id,
                status__in=[LessonStatus.CONFIRMED, LessonStatus.COMPLETED],
            ).exists()
        ):
            raise not_allowed()
        person = get_object_or_404(Person, pk=learner_id)
        data = progress(person.pk, request.user.instructor_id)
        if request.user.role == Role.LEARNER:
            data["sharing"] = sharing(person, data["skills"])
        return Response(ProgressSerializer(data).data, headers={"Cache-Control": "no-store"})
