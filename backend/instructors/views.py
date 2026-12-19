from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from instructors import services
from instructors.serializers import (
    InstructorInputSerializer,
    InstructorSerializer,
    InstructorTodaySerializer,
    LeaveInputSerializer,
)


class TodayView(APIView):
    permission_classes = [only(Role.INSTRUCTOR)]

    @extend_schema(responses=InstructorTodaySerializer)
    def get(self, request):
        return Response(InstructorTodaySerializer(services.today(request.user.instructor_id)).data)


class InstructorListView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=InstructorSerializer(many=True))
    def get(self, request):
        return Response(InstructorSerializer(services.list_instructors(), many=True).data)

    @extend_schema(request=InstructorInputSerializer, responses={201: InstructorSerializer})
    def post(self, request):
        form = InstructorInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(
            InstructorSerializer(services.save_instructor(form.validated_data)).data, status=201
        )


class InstructorDetailView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=InstructorSerializer)
    def get(self, request, id):
        from django.shortcuts import get_object_or_404

        from instructors.models import Instructor

        return Response(InstructorSerializer(services.detail(get_object_or_404(Instructor, pk=id))).data)

    @extend_schema(request=InstructorInputSerializer, responses=InstructorSerializer)
    def put(self, request, id):
        form = InstructorInputSerializer(data=request.data, partial=True)
        form.is_valid(raise_exception=True)
        return Response(InstructorSerializer(services.save_instructor(form.validated_data, id)).data)


class InstructorLeaveView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=LeaveInputSerializer, responses={201: InstructorSerializer})
    def post(self, request, id):
        form = LeaveInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(
            InstructorSerializer(services.add_leave(id, form.validated_data)).data, status=201
        )


class InstructorLeaveDetailView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=LeaveInputSerializer, responses=InstructorSerializer)
    def put(self, request, id, leave_id):
        form = LeaveInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(
            InstructorSerializer(services.update_leave(id, leave_id, form.validated_data)).data
        )
