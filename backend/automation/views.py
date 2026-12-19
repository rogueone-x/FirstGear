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
    ContactOutcomeSerializer,
    IncidentSerializer,
    LeaveRecordedSerializer,
    RecoveryPlanSerializer,
    ReviewedSerializer,
    TodayPreparedSerializer,
)
from common.errors import ErrorSerializer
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
            "reported_by_you": plan.breakdown.reported_by_id == request.user.pk,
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
        responses={200: RecoveryPlanSerializer, 409: ErrorSerializer},
        description="Choose another option. Returns the whole plan, as other fixes may change too. "
        "409 REVIEW_CHANGED, with the current plan in `options`, if it changed since it was read.",
    )
    def put(self, request, plan_id, item_id):
        data = ChooseFixSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        recovery.choose(
            plan_id, item_id, data.validated_data["chosen"],
            data.validated_data["expected_review_revision"],
        )
        return Response(RecoveryPlanSerializer(recovery.plan_details(plan_id)).data)


class ApproveRecoveryPlanView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=ReviewedSerializer,
        responses={200: ApprovalSerializer, 409: ErrorSerializer},
        description="Applies every reviewed fix that still holds. 409 REVIEW_CHANGED, with the "
        "current plan in `options` and nothing applied, if the plan changed since it was read.",
    )
    def post(self, request, plan_id):
        data = ReviewedSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        result = recovery.approve(
            plan_id, request.user, data.validated_data["expected_review_revision"]
        )
        return Response(ApprovalSerializer(result).data)


class ContactOutcomeView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=ContactOutcomeSerializer,
        responses={201: RecoveryPlanSerializer, 409: ErrorSerializer},
        description="Records what came of a call, also once the plan is closed. Returns the plan.",
    )
    def post(self, request, plan_id):
        data = ContactOutcomeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        recovery.record_contact(plan_id, request.user, **data.validated_data)
        return Response(RecoveryPlanSerializer(recovery.plan_details(plan_id)).data, status=201)


class PrepareTodayView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        request=None,
        responses=TodayPreparedSerializer,
        description="Plans today's lessons for leave already recorded. Approves nothing.",
    )
    def post(self, request, id, leave_id):
        plan = recovery.prepare_today(id, leave_id)
        return Response(TodayPreparedSerializer({"recovery_plan_id": plan and plan.pk}).data)


class MyIncidentsView(APIView):
    permission_classes = [only(Role.INSTRUCTOR)]

    @extend_schema(responses=IncidentSerializer(many=True))
    def get(self, request):
        return Response(IncidentSerializer(recovery.reported_incidents(request.user), many=True).data)


class MyIncidentView(APIView):
    permission_classes = [only(Role.INSTRUCTOR)]

    @extend_schema(responses=IncidentSerializer)
    def get(self, request, plan_id):
        return Response(IncidentSerializer(recovery.reported_incident(request.user, plan_id)).data)
