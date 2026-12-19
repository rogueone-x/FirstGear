from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken

from accounts import invitations
from accounts.models import Invitation, Role
from accounts.permissions import only
from accounts.serializers import LoggedInSerializer, LoginSerializer, MeSerializer
from common.errors import ErrorSerializer, not_logged_in


class LoginView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(request=LoginSerializer, responses=LoggedInSerializer)
    def post(self, request):
        data = LoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = authenticate(request, **data.validated_data)
        if user is None:
            raise not_logged_in("That email and password don't match. Check both and try again.")
        token = str(AccessToken.for_user(user))
        return Response(LoggedInSerializer({"token": token, "role": user.role}).data)


class MeView(APIView):
    permission_classes = [only(Role.LEARNER, Role.INSTRUCTOR, Role.OFFICE)]

    @extend_schema(responses=MeSerializer)
    def get(self, request):
        return Response(MeSerializer(request.user).data)


class InvitationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    activated = serializers.BooleanField(help_text="They have set a password.")
    email_status = serializers.ChoiceField(
        choices=Invitation.EmailStatus.choices, allow_null=True, help_text="Null if not recorded."
    )
    issued_at = serializers.DateTimeField()
    expires_at = serializers.DateTimeField()
    expired = serializers.BooleanField()
    can_reissue = serializers.BooleanField()


class InvitationView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        responses={200: InvitationSerializer, 404: ErrorSerializer},
        description="404 if this person has no login yet.",
    )
    def get(self, request, learner_id):
        return Response(InvitationSerializer(invitations.state(learner_id)).data)


class ReissueInvitationView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=None,
        responses={200: InvitationSerializer, 409: ErrorSerializer, 429: ErrorSerializer},
        description="Emails a new link and ends the earlier ones. Check `email_status` afterwards.",
    )
    def post(self, request, learner_id):
        return Response(InvitationSerializer(invitations.reissue(learner_id)).data)


class SetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False, max_length=256)


class SetPasswordView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(request=SetPasswordSerializer, responses={204: None})
    def post(self, request):
        form = SetPasswordSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        invitations.set_password(**form.validated_data)
        return Response(status=204)
