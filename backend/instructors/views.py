from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common import clock
from instructors import services
from instructors.models import Instructor
from instructors.serializers import (
    InstructorHoursSerializer,
    InstructorInputSerializer,
    InstructorSerializer,
    InstructorTodaySerializer,
    MonthQuerySerializer,
    OfficeHoursSerializer,
)


class TodayView(APIView):
    permission_classes = [only(Role.INSTRUCTOR)]

    @extend_schema(responses=InstructorTodaySerializer)
    def get(self, request):
        return Response(InstructorTodaySerializer(services.today(request.user.instructor_id)).data)


def selected_month(request):
    if "month" in request.query_params and not request.query_params["month"]:
        raise serializers.ValidationError({"month": "Enter a valid month."})
    form = MonthQuerySerializer(data=request.query_params)
    form.is_valid(raise_exception=True)
    return form.validated_data.get("month", clock.now().astimezone(services.IST).strftime("%Y-%m"))


class MyHoursView(APIView):
    permission_classes = [only(Role.INSTRUCTOR)]

    @extend_schema(parameters=[MonthQuerySerializer], responses=InstructorHoursSerializer)
    def get(self, request):
        month = selected_month(request)
        instructor = Instructor.objects.get(pk=request.user.instructor_id)
        return Response(InstructorHoursSerializer(services.hours(instructor, month)).data)


class OfficeHoursView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(parameters=[MonthQuerySerializer], responses=OfficeHoursSerializer)
    def get(self, request):
        return Response(OfficeHoursSerializer(services.all_hours(selected_month(request))).data)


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

        return Response(InstructorSerializer(services.with_affected(get_object_or_404(Instructor, pk=id))).data)

    @extend_schema(request=InstructorInputSerializer, responses=InstructorSerializer)
    def put(self, request, id):
        form = InstructorInputSerializer(data=request.data, partial=True)
        form.is_valid(raise_exception=True)
        return Response(InstructorSerializer(services.save_instructor(form.validated_data, id)).data)
