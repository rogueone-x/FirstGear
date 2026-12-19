from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common import clock
from common.errors import not_allowed
from scheduling import services
from scheduling.serializers import (
    DayQuerySerializer,
    DaySerializer,
    SlotsQuerySerializer,
    SlotsSerializer,
)
from scheduling.services import IST, day_board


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
