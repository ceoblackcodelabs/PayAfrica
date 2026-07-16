import json
import logging
from decimal import Decimal
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from .models import MpesaTransaction
from .serializers import (
    MpesaTransactionSerializer,
    InitiateSTKPushSerializer,
    CheckStatusSerializer
)
from .utils import (
    initiate_stk_push,
    query_transaction_status,
    format_phone_number
)

logger = logging.getLogger(__name__)

# ============================================================================
# API: INITIATE STK PUSH
# ============================================================================

@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
def initiate_stk_push_api(request):
    """
    API endpoint to initiate M-Pesa STK Push

    Request Body:
    {
        "phone_number": "2547XXXXXXXX",
        "amount": 1000,
        "account_reference": "INV-12345",
        "transaction_desc": "Payment for invoice",
        "metadata": {"customer_id": 123}  # Optional
    }

    Response:
    {
        "success": true,
        "data": {
            "id": 1,
            "checkout_request_id": "ws_CO_123456789",
            "merchant_request_id": "12345-67890",
            "status": "pending",
            "message": "STK Push sent successfully"
        }
    }
    """
    try:
        # Validate request data
        serializer = InitiateSTKPushSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Validation error',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data

        # Extract data
        phone_number = data.get('phone_number')
        amount = data.get('amount')
        account_reference = data.get('account_reference')
        transaction_desc = data.get('transaction_desc')
        metadata = data.get('metadata', {})

        # Format phone number
        formatted_phone = format_phone_number(phone_number)
        if not formatted_phone:
            return Response({
                'success': False,
                'error': 'Invalid phone number format. Use 2547XXXXXXXX'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Create transaction record
        transaction = MpesaTransaction.objects.create(
            phone_number=formatted_phone,
            amount=amount,
            account_reference=account_reference,
            transaction_desc=transaction_desc,
            metadata=metadata,
            status='pending'
        )

        # Initiate STK Push
        result = initiate_stk_push(
            phone_number=formatted_phone,
            amount=float(amount),
            account_reference=account_reference,
            transaction_desc=transaction_desc,
            metadata=metadata
        )

        if result and result.get('success'):
            # Update transaction with M-Pesa details
            transaction.checkout_request_id = result.get('checkout_request_id')
            transaction.merchant_request_id = result.get('merchant_request_id')
            transaction.response_code = result.get('response_code')
            transaction.response_description = result.get('response_description')
            transaction.save()

            return Response({
                'success': True,
                'data': {
                    'id': transaction.id,
                    'checkout_request_id': transaction.checkout_request_id,
                    'merchant_request_id': transaction.merchant_request_id,
                    'status': transaction.status,
                    'message': 'STK Push sent successfully. Please check your phone to complete payment.'
                }
            }, status=status.HTTP_200_OK)
        else:
            # Update transaction as failed
            error_msg = result.get('error', 'Failed to initiate payment') if result else 'Failed to initiate payment'
            transaction.response_description = error_msg
            transaction.status = 'failed'
            transaction.save()

            return Response({
                'success': False,
                'error': error_msg,
                'response_code': result.get('response_code') if result else None
            }, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        logger.error(f"STK Push initiation error: {str(e)}", exc_info=True)
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ============================================================================
# API: CHECK TRANSACTION STATUS
# ============================================================================

@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
def check_transaction_status_api(request):
    """
    API endpoint to check STK Push transaction status

    Request Body:
    {
        "checkout_request_id": "ws_CO_123456789"
    }

    Response:
    {
        "success": true,
        "data": {
            "id": 1,
            "checkout_request_id": "ws_CO_123456789",
            "transaction_id": "NCL123456789",
            "amount": 1000,
            "phone_number": "2547XXXXXXXX",
            "status": "success",
            "result_desc": "The service request is processed successfully.",
            "created_at": "2024-01-01T12:00:00Z",
            "updated_at": "2024-01-01T12:05:00Z"
        }
    }
    """
    try:
        # Validate request data
        serializer = CheckStatusSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Validation error',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        checkout_request_id = serializer.validated_data.get('checkout_request_id')

        # Get transaction from database
        try:
            transaction = MpesaTransaction.objects.get(checkout_request_id=checkout_request_id)
        except MpesaTransaction.DoesNotExist:
            return Response({
                'success': False,
                'error': 'Transaction not found'
            }, status=status.HTTP_404_NOT_FOUND)

        # If transaction is still pending, query M-Pesa for status
        if transaction.status == 'pending':
            try:
                status_result = query_transaction_status(checkout_request_id)

                if status_result:
                    if status_result.get('status') == 'success':
                        transaction.mark_success(status_result.get('transaction_id'))

                        # Update additional fields
                        if status_result.get('amount'):
                            transaction.amount = status_result.get('amount')
                            transaction.save(update_fields=['amount'])

                    elif status_result.get('status') == 'cancelled':
                        transaction.mark_cancelled(status_result.get('result_desc'))

                    elif status_result.get('status') == 'failed':
                        transaction.mark_failed(status_result.get('result_desc'))

            except Exception as e:
                logger.error(f"Error querying transaction status: {str(e)}")
                return Response({
                    'success': False,
                    'error': 'Unable to verify transaction status. Please check your M-Pesa messages.'
                }, status=status.HTTP_200_OK)

        # Return transaction data
        transaction_data = MpesaTransactionSerializer(transaction).data

        return Response({
            'success': True,
            'data': transaction_data
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Status check error: {str(e)}", exc_info=True)
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ============================================================================
# API: GET TRANSACTION BY REFERENCE
# ============================================================================

@api_view(['GET'])
@permission_classes([AllowAny])
def get_transaction_by_reference(request, account_reference):
    """
    API endpoint to get transaction by account reference

    Response:
    {
        "success": true,
        "data": [...]
    }
    """
    try:
        transactions = MpesaTransaction.objects.filter(
            account_reference=account_reference
        ).order_by('-created_at')

        if not transactions.exists():
            return Response({
                'success': False,
                'error': 'No transactions found for this reference'
            }, status=status.HTTP_404_NOT_FOUND)

        data = MpesaTransactionSerializer(transactions, many=True).data

        return Response({
            'success': True,
            'data': data
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Error fetching transactions: {str(e)}", exc_info=True)
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ============================================================================
# M-PESA CALLBACK
# ============================================================================

@csrf_exempt
@require_http_methods(["POST"])
def mpesa_callback(request):
    """
    M-Pesa STK Push callback endpoint
    This is called by Safaricom when the user completes/cancels the payment
    """
    try:
        # Parse callback data
        callback_data = json.loads(request.body)
        logger.info(f"M-Pesa callback received: {json.dumps(callback_data, indent=2)}")

        # Extract relevant data from callback
        stk_callback = callback_data.get('Body', {}).get('stkCallback', {})

        result_code = stk_callback.get('ResultCode')
        result_desc = stk_callback.get('ResultDesc')
        merchant_request_id = stk_callback.get('MerchantRequestID')
        checkout_request_id = stk_callback.get('CheckoutRequestID')

        # Get callback metadata
        callback_metadata = stk_callback.get('CallbackMetadata', {})

        # Find the transaction
        try:
            transaction = MpesaTransaction.objects.get(
                checkout_request_id=checkout_request_id
            )
        except MpesaTransaction.DoesNotExist:
            logger.error(f"Transaction not found for CheckoutRequestID: {checkout_request_id}")
            return JsonResponse({'ResultCode': 1, 'ResultDesc': 'Transaction not found'}, status=404)

        # Update transaction with callback data
        transaction.result_code = result_code
        transaction.result_desc = result_desc
        transaction.callback_received_at = timezone.now()

        if result_code == '0':
            # Payment successful
            amount_paid = None
            transaction_id = None

            # Extract metadata
            if callback_metadata:
                for item in callback_metadata.get('Item', []):
                    if item.get('Name') == 'Amount':
                        amount_paid = Decimal(item.get('Value', 0))
                    elif item.get('Name') == 'MpesaReceiptNumber':
                        transaction_id = item.get('Value')

            # Mark transaction as success
            transaction.mark_success(transaction_id)

            # Update amount if different
            if amount_paid and amount_paid != transaction.amount:
                transaction.amount = amount_paid
                transaction.save(update_fields=['amount'])

            logger.info(f"Transaction {transaction.id} completed successfully. Receipt: {transaction_id}")

        else:
            # Payment failed
            if result_code in ['1037', '1032']:
                transaction.mark_cancelled(result_desc)
            else:
                transaction.mark_failed(result_desc)
            logger.warning(f"Transaction {transaction.id} failed: {result_desc}")

        transaction.save()

        # Return success response to M-Pesa
        return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Success'})

    except Exception as e:
        logger.error(f"Callback processing error: {str(e)}", exc_info=True)
        return JsonResponse({'ResultCode': 1, 'ResultDesc': f'Error: {str(e)}'}, status=500)


# ============================================================================
# API: GET ALL TRANSACTIONS
# ============================================================================

@api_view(['GET'])
@permission_classes([AllowAny])
def get_all_transactions(request):
    """
    API endpoint to get all transactions

    Query Parameters (optional):
    - status: Filter by status (pending, success, failed, cancelled, timeout)
    - limit: Number of records to return (default: 100)
    - offset: Number of records to skip (default: 0)

    Response:
    {
        "success": true,
        "data": {
            "count": 10,
            "transactions": [...]
        }
    }
    """
    try:
        # Get query parameters
        status_filter = request.GET.get('status', None)
        limit = int(request.GET.get('limit', 100))
        offset = int(request.GET.get('offset', 0))

        # Build queryset
        queryset = MpesaTransaction.objects.all().order_by('-created_at')

        # Apply status filter if provided
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        # Apply pagination
        total_count = queryset.count()
        queryset = queryset[offset:offset + limit]

        # Serialize data
        serializer = MpesaTransactionSerializer(queryset, many=True)

        return Response({
            'success': True,
            'data': {
                'count': total_count,
                'transactions': serializer.data
            }
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Error fetching transactions: {str(e)}", exc_info=True)
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)