from threading import Lock

from django.utils.timezone import is_naive
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import Role, User
from accounts.permissions import only
from accounts.serializers import LoggedInSerializer
from common import clock
from common.demo.monday import MONDAY, SEEDED_EMAILS, load_monday
from common.errors import not_found

clock_lock = Lock()


class OffsetDateTimeField(serializers.DateTimeField):
    def enforce_timezone(self, value):
        if is_naive(value):
            raise serializers.ValidationError("Include a time zone offset.")
        return super().enforce_timezone(value)


class ClockSerializer(serializers.Serializer):
    now = OffsetDateTimeField(input_formats=["iso-8601"])


class SnapshotSerializer(serializers.Serializer):
    snapshot = serializers.ChoiceField(choices=["monday"])


class LoadedSnapshotSerializer(LoggedInSerializer, SnapshotSerializer, ClockSerializer):
    pass


class SeededLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()


class DemoView(APIView):
    permission_classes = [only(Role.OFFICE)]


class ClockView(DemoView):
    @extend_schema(request=ClockSerializer, responses=ClockSerializer)
    def post(self, request):
        data = ClockSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        now = data.validated_data["now"]
        with clock_lock:
            clock.replace(clock.FrozenClock(now))
        return Response(data.data)


class LoadView(DemoView):
    @extend_schema(request=SnapshotSerializer, responses=LoadedSnapshotSerializer)
    def post(self, request):
        data = SnapshotSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        with clock_lock:
            office = load_monday()
            clock.replace(clock.FrozenClock(MONDAY))
        result = LoadedSnapshotSerializer(
            {
                "snapshot": data.validated_data["snapshot"],
                "now": MONDAY,
                "token": str(AccessToken.for_user(office)),
                "role": office.role,
            }
        )
        return Response(result.data)


class LoginAsView(DemoView):
    @extend_schema(request=SeededLoginSerializer, responses=LoggedInSerializer)
    def post(self, request):
        data = SeededLoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        email = data.validated_data["email"].lower()
        if email not in SEEDED_EMAILS:
            raise not_found()
        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            raise not_found() from None
        token = str(AccessToken.for_user(user))
        return Response(LoggedInSerializer({"token": token, "role": user.role}).data)
