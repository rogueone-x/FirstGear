from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from automation import recovery
from automation.attention import attention_items
from automation.serializers import (
    AttentionItemSerializer,
    BreakdownReportedSerializer,
    RecoveryPlanSerializer,
)
from common.serializers import RefSerializer


class AttentionView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=AttentionItemSerializer(many=True))
    def get(self, request):
        return Response(AttentionItemSerializer(attention_items(), many=True).data)


class BreakdownView(APIView):
    permission_classes = [only(Role.INSTRUCTOR, Role.OFFICE)]

    @extend_schema(
        request=None,
        responses={200: BreakdownReportedSerializer, 201: BreakdownReportedSerializer},
        description="200 if this breakdown was already reported, with the same plan.",
    )
    def post(self, request, vehicle_id):
        plan, is_new = recovery.report_breakdown(vehicle_id, request.user)
        reported = {
            "vehicle": plan.breakdown.vehicle,
            "recovery_plan_id": plan.pk,
            "affected_lessons": plan.items.count(),
        }
        return Response(
            BreakdownReportedSerializer(reported).data, status=201 if is_new else 200
        )


class ReturnVehicleView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=None, responses=RefSerializer)
    def post(self, request, vehicle_id):
        return Response(RefSerializer(recovery.return_vehicle(vehicle_id)).data)


class RecoveryPlanView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=RecoveryPlanSerializer)
    def get(self, request, plan_id):
        return Response(RecoveryPlanSerializer(recovery.plan_details(plan_id)).data)
