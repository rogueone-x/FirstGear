from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common.errors import ErrorSerializer
from learners.models import Person
from licensing import rto
from licensing.serializers import (
    BookTestSerializer,
    LicenceDetailSerializer,
    LicenceInputSerializer,
    LicenceSerializer,
    RTOTestSerializer,
    TestResultSerializer,
)
from licensing.services import licence_detail, record_licence


class LicenceView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(responses=LicenceDetailSerializer)
    def get(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        return Response(LicenceDetailSerializer(licence_detail(person)).data)


class RecordLicenceView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=LicenceInputSerializer, responses={200: LicenceSerializer, 201: LicenceSerializer}
    )
    def post(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        data = LicenceInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        licence, created = record_licence(person, **data.validated_data)
        return Response(LicenceSerializer(licence).data, status=201 if created else 200)


class BookTestView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=BookTestSerializer,
        responses={200: RTOTestSerializer, 201: RTOTestSerializer, 409: ErrorSerializer,
                   422: ErrorSerializer},
    )
    def post(self, request, learner_id):
        data = BookTestSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        test, created = rto.book_test(learner_id, **data.validated_data)
        return Response(RTOTestSerializer(test).data, status=201 if created else 200)


class ReserveTestCarView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=None,
        responses={200: RTOTestSerializer, 409: ErrorSerializer, 422: ErrorSerializer},
        description="Reserves a car again, at the same time, for a test whose reservation was cancelled.",
    )
    def post(self, request, test_id):
        return Response(RTOTestSerializer(rto.repair_reservation(test_id)).data)


class TestResultView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=TestResultSerializer, responses={200: RTOTestSerializer, 422: ErrorSerializer})
    def post(self, request, test_id):
        data = TestResultSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        test = rto.record_result(test_id, **data.validated_data)
        return Response(RTOTestSerializer(test).data)
