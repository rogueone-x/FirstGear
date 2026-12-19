from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from fleet import services
from fleet.models import Vehicle
from fleet.serializers import (
    FineConfirmSerializer,
    FineInputSerializer,
    FineSerializer,
    VehicleExpenseInputSerializer,
    VehicleExpenseSerializer,
    VehicleInputSerializer,
    VehicleSerializer,
)


class VehicleListView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=VehicleSerializer(many=True))
    def get(self, request):
        return Response(VehicleSerializer(services.list_vehicles(), many=True).data)


class VehicleDetailView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=VehicleSerializer)
    def get(self, request, id):
        vehicle = get_object_or_404(Vehicle, pk=id)
        return Response(VehicleSerializer(services.detail(vehicle)).data)

    @extend_schema(request=VehicleInputSerializer, responses=VehicleSerializer)
    def put(self, request, id):
        form = VehicleInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(
            VehicleSerializer(services.renew(id, form.validated_data["due_dates"])).data
        )


class VehicleExpenseView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=VehicleExpenseInputSerializer, responses={201: VehicleExpenseSerializer})
    def post(self, request, id):
        form = VehicleExpenseInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(
            VehicleExpenseSerializer(services.record_expense(id, form.validated_data)).data,
            status=201,
        )


class FineView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=FineInputSerializer, responses={201: FineSerializer})
    def post(self, request):
        form = FineInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(FineSerializer(services.record_fine(form.validated_data)).data, status=201)


class FineConfirmView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=FineConfirmSerializer, responses=FineSerializer)
    def post(self, request, id):
        form = FineConfirmSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(FineSerializer(services.confirm_fine(id, **form.validated_data)).data)
