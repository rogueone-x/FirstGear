from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import Role
from accounts.permissions import only
from accounts.serializers import LoggedInSerializer, LoginSerializer, MeSerializer
from common.errors import not_logged_in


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
