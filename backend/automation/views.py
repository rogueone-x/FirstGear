from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from automation import recovery
from automation.attention import attention_items
from automation.serializers import (
    ApprovalSerializer,
    AttentionItemSerializer,
    BreakdownReportedSerializer,
    ChooseFixSerializer,
    LeaveRecordedSerializer,
    RecoveryPlanSerializer,
)
from common.serializers import RefSerializer
from instructors.serializers import LeaveInputSerializer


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


class LeaveView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=LeaveInputSerializer, responses={201: LeaveRecordedSerializer})
    def post(self, request, id):
        form = LeaveInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        recorded = recovery.record_leave(id, form.validated_data)
        return Response(LeaveRecordedSerializer(recorded).data, status=201)


class LeaveDetailView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=LeaveInputSerializer,
        responses=LeaveRecordedSerializer,
        description="Today's lessons join or drop out of the plan as the leave now affects them.",
    )
    def put(self, request, id, leave_id):
        form = LeaveInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        corrected = recovery.correct_leave(id, leave_id, form.validated_data)
        return Response(LeaveRecordedSerializer(corrected).data)


class RecoveryPlanView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=RecoveryPlanSerializer)
    def get(self, request, plan_id):
        return Response(RecoveryPlanSerializer(recovery.plan_details(plan_id)).data)


class RecoveryItemView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=ChooseFixSerializer,
        responses=RecoveryPlanSerializer,
        description="Choose another option. Returns the whole plan, as other fixes may change too.",
    )
    def put(self, request, plan_id, item_id):
        data = ChooseFixSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        recovery.choose(plan_id, item_id, data.validated_data["chosen"])
        return Response(RecoveryPlanSerializer(recovery.plan_details(plan_id)).data)


class ApproveRecoveryPlanView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=None,
        responses=ApprovalSerializer,
        description="Applies every fix that still holds. Approving again is harmless.",
    )
    def post(self, request, plan_id):
        return Response(ApprovalSerializer(recovery.approve(plan_id, request.user)).data)
