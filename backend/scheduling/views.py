from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common import clock
from scheduling.serializers import DayQuerySerializer, DaySerializer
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
