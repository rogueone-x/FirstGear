from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from learners.models import Person
from licensing.serializers import (
    LicenceInputSerializer,
    LicenceSerializer,
    LicenceSummarySerializer,
)
from licensing.services import licence_summary, record_licence


class LicenceView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(responses=LicenceSummarySerializer)
    def get(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        return Response(LicenceSummarySerializer(licence_summary(person)).data)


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
