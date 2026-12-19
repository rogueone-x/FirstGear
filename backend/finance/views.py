from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common.errors import ApiError, invalid
from finance import services
from finance.export import business_csv
from finance.models import Charge, Payment
from finance.serializers import (
    BillSerializer,
    BusinessSerializer,
    ChargeInputSerializer,
    PaymentInputSerializer,
)
from learners.models import Person
from notifications.services import send_email


class BusinessView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(
        parameters=[OpenApiParameter(
            name="period", type=str, enum=["today", "week", "month"],
            description="Defaults to today.",
        )],
        responses=BusinessSerializer,
    )
    def get(self, request):
        return Response(BusinessSerializer(self.figures(request)).data)

    def figures(self, request):
        period = serializers.ChoiceField(choices=["today", "week", "month"])
        try:
            value = period.run_validation(request.query_params.get("period", "today"))
        except serializers.ValidationError:
            raise invalid("Choose today, week or month.", field="period") from None
        return services.business(value)


class BusinessExportView(BusinessView):
    @extend_schema(parameters=[OpenApiParameter("period", str, enum=["today", "week", "month"])],
                   responses={(200, "text/csv"): bytes})
    def get(self, request):
        data = self.figures(request)
        response = HttpResponse(business_csv(data), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="business-{data["period"]}.csv"'
        return response


class BillView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(responses=BillSerializer)
    def get(self, request, learner_id):
        person = get_object_or_404(services.bill_people(Person.objects.all()), pk=learner_id)
        return Response(BillSerializer(services.learner_bill(person)).data)


class PaymentsView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=PaymentInputSerializer, responses={201: BillSerializer})
    def post(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        data = PaymentInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        Payment.objects.create(person=person, received_by=request.user, **data.validated_data)
        return Response(BillSerializer(services.learner_bill(person)).data, status=201)


class ChargesView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=ChargeInputSerializer, responses={201: BillSerializer})
    def post(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        data = ChargeInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        Charge.objects.create(person=person, **data.validated_data)
        return Response(BillSerializer(services.learner_bill(person)).data, status=201)


class PaymentReminderView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=None, responses={204: None})
    def post(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        bill = services.learner_bill(person)
        if not bill["reminder_due_on"]:
            raise invalid("There is no balance reminder due for this learner.")
        if not person.email:
            raise invalid("This learner has no email address on record.")
        if not send_email(
            recipient=person.email,
            subject="FirstGear: balance reminder before your driving test",
            body=(f"Hi {person.name}, your FirstGear balance is {services.rupees(bill['balance_paise'])}. "
                  f"Your driving test is on {bill['reminder_due_on']:%d %B %Y}. "
                  "Please contact the office if you have questions about your bill."),
        ):
            raise ApiError(503, "EMAIL_FAILED", "The reminder could not be delivered. Try again.")
        return Response(status=204)
