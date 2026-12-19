from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from crm import services
from crm.serializers import (
    EnquiryInputSerializer,
    EnquirySerializer,
    FollowUpInputSerializer,
    FollowUpSerializer,
)


class EnquiryCreateView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=EnquiryInputSerializer, responses={201: EnquirySerializer})
    def post(self, request):
        form = EnquiryInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(
            EnquirySerializer(services.create_enquiry(form.validated_data)).data, status=201
        )


class EnquiryDetailView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=EnquirySerializer)
    def get(self, request, person_id):
        return Response(
            EnquirySerializer(services.person_details(services.get_person(person_id))).data
        )


class FollowUpView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=FollowUpInputSerializer, responses={201: FollowUpSerializer})
    def post(self, request, person_id):
        form = FollowUpInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(
            FollowUpSerializer(
                services.follow_up(person_id, request.user, form.validated_data["note"])
            ).data,
            status=201,
        )
