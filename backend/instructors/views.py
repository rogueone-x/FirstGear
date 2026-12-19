from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from instructors.serializers import InstructorTodaySerializer
from instructors.services import today


class TodayView(APIView):
    permission_classes = [only(Role.INSTRUCTOR)]

    @extend_schema(responses=InstructorTodaySerializer)
    def get(self, request):
        return Response(InstructorTodaySerializer(today(request.user.instructor_id)).data)
