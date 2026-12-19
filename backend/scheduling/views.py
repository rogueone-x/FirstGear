from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common.errors import not_allowed
from scheduling import services
from scheduling.serializers import SlotsQuerySerializer, SlotsSerializer


class SlotsView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(parameters=[SlotsQuerySerializer], responses=SlotsSerializer)
    def get(self, request):
        query = SlotsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        asked = query.validated_data
        if request.user.role == Role.LEARNER and asked["learner_id"] != request.user.person_id:
            raise not_allowed()
        options = services.free_times(
            asked["learner_id"], asked["from"], asked["to"], asked.get("replacing")
        )
        return Response(SlotsSerializer({"options": options}).data)
