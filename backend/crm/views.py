from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common import clock
from common.errors import ApiError
from crm import services
from crm.serializers import (
    EnquiryInputSerializer,
    EnquirySerializer,
    FollowUpInputSerializer,
    FollowUpSerializer,
    HandleRepeatInputSerializer,
    JoinInputSerializer,
    RepeatEnquirySerializer,
)


class JoinThrottle(SimpleRateThrottle):
    rate = "10/hour"  # Generous, as a college or a mobile network can share one address
    scope = "join"

    @staticmethod
    def timer():
        return clock.now().timestamp()

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class JoinView(APIView):
    """The public form. Its answer never depends on whether the person is already known."""

    authentication_classes = []
    permission_classes = []

    @extend_schema(request=JoinInputSerializer, responses={204: None})
    def post(self, request):
        form = JoinInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        data = dict(form.validated_data)
        data["phone"] = services.normalise_phone(data["phone"])
        # Only complete forms count, so a typo doesn't use up anyone's attempts.
        if not JoinThrottle().allow_request(request, self):
            raise ApiError(
                429, "TOO_MANY_REQUESTS", "Too many requests. Please try again in an hour."
            )
        if not data.pop("homepage", ""):
            services.receive_from_website(data)
        return Response(status=204)


class HandleRepeatView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=HandleRepeatInputSerializer, responses=RepeatEnquirySerializer)
    def post(self, request, person_id, repeat_id):
        form = HandleRepeatInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        row = services.handle_repeat(
            person_id, repeat_id, request.user, form.validated_data["note"]
        )
        return Response(RepeatEnquirySerializer(row).data)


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
