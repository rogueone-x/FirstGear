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
