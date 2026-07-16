from rest_framework import serializers
from .models import MpesaTransaction

class MpesaTransactionSerializer(serializers.ModelSerializer):
    """Serializer for M-Pesa transactions"""

    class Meta:
        model = MpesaTransaction
        fields = [
            'id',
            'phone_number',
            'amount',
            'account_reference',
            'transaction_desc',
            'checkout_request_id',
            'merchant_request_id',
            'response_code',
            'response_description',
            'result_code',
            'result_desc',
            'transaction_id',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'checkout_request_id',
            'merchant_request_id',
            'response_code',
            'response_description',
            'result_code',
            'result_desc',
            'transaction_id',
            'status',
            'created_at',
            'updated_at',
        ]


class InitiateSTKPushSerializer(serializers.Serializer):
    """Serializer for initiating STK Push"""

    phone_number = serializers.CharField(max_length=15, required=True)
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=True, min_value=1)
    account_reference = serializers.CharField(max_length=20, required=True)
    transaction_desc = serializers.CharField(max_length=50, required=True)
    metadata = serializers.JSONField(required=False, default=dict)


class CheckStatusSerializer(serializers.Serializer):
    """Serializer for checking transaction status"""

    checkout_request_id = serializers.CharField(max_length=100, required=True)