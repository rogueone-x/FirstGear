from rest_framework import serializers

from finance.models import Charge, Payment


class PaymentInputSerializer(serializers.Serializer):
    amount_paise = serializers.IntegerField(min_value=1, max_value=2_147_483_647)
    method = serializers.ChoiceField(choices=Payment.Method.choices)


class ChargeInputSerializer(serializers.Serializer):
    amount_paise = serializers.IntegerField(min_value=1, max_value=2_147_483_647)
    kind = serializers.ChoiceField(choices=Charge.Kind.choices)
    description = serializers.CharField(max_length=120)


class BillLineSerializer(serializers.Serializer):
    description = serializers.CharField()
    amount_paise = serializers.IntegerField()
    gst_paise = serializers.IntegerField()


class BillPaymentSerializer(PaymentInputSerializer):
    id = serializers.CharField()
    received_at = serializers.DateTimeField()


class BillSerializer(serializers.Serializer):
    learner = serializers.CharField()
    school_charges = BillLineSerializer(many=True)
    government_fees = BillLineSerializer(many=True)
    payments = BillPaymentSerializer(many=True)
    total_paise = serializers.IntegerField()
    paid_paise = serializers.IntegerField()
    balance_paise = serializers.IntegerField()
    reminder_due_on = serializers.DateField(allow_null=True)


class BusinessCourseSerializer(serializers.Serializer):
    code = serializers.CharField()
    name = serializers.CharField()
    amount_paise = serializers.IntegerField()


class BusinessDueSerializer(serializers.Serializer):
    learner_id = serializers.IntegerField()
    learner = serializers.CharField()
    balance_paise = serializers.IntegerField()


class BusinessSerializer(serializers.Serializer):
    period = serializers.ChoiceField(choices=["today", "week", "month"])
    from_date = serializers.DateField()
    to_date = serializers.DateField()
    has_data = serializers.BooleanField()
    courses = BusinessCourseSerializer(many=True)
    extra_lessons_paise = serializers.IntegerField()
    licence_services_paise = serializers.IntegerField()
    refresher_lessons_paise = serializers.IntegerField()
    school_charges_paise = serializers.IntegerField()
    government_fees_paise = serializers.IntegerField()
    receipts_by_method_paise = serializers.DictField(child=serializers.IntegerField())
    receipts_paise = serializers.IntegerField()
    dues = BusinessDueSerializer(many=True)
