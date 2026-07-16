import json
import requests
from django.shortcuts import render, redirect
from django.views import View
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.conf import settings
from django.urls import reverse
from decouple import config

class TestDashboardView(View):
    """Main dashboard for testing M-Pesa APIs"""
    template_name = 'test_mpesa/dashboard.html'

    def get(self, request):
        context = {
            'api_base_url': request.build_absolute_uri('/'),
            'mpesa_environment': config('MPESA_ENVIRONMENT', default='sandbox'),
            'mpesa_callback_url': config('MPESA_CALLBACK_URL', default=''),
        }
        return render(request, self.template_name, context)


class InitiateSTKPushView(View):
    """Test STK Push initiation"""
    template_name = 'test_mpesa/initiate_stk_push.html'

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        try:
            # Get form data
            phone_number = request.POST.get('phone_number')
            amount = request.POST.get('amount')
            account_reference = request.POST.get('account_reference')
            transaction_desc = request.POST.get('transaction_desc')
            metadata = request.POST.get('metadata', '{}')

            # Parse metadata
            try:
                metadata_dict = json.loads(metadata) if metadata else {}
            except json.JSONDecodeError:
                metadata_dict = {}

            # Prepare API request
            api_url = request.build_absolute_uri('/api/stk-push/')
            payload = {
                'phone_number': phone_number,
                'amount': float(amount),
                'account_reference': account_reference,
                'transaction_desc': transaction_desc,
                'metadata': metadata_dict
            }

            # Make API request
            response = requests.post(
                api_url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )

            result = response.json()

            if response.status_code == 200 and result.get('success'):
                messages.success(request, f"✅ STK Push sent successfully! Checkout ID: {result.get('data', {}).get('checkout_request_id')}")
                # Store checkout_id in session for status check
                request.session['last_checkout_id'] = result.get('data', {}).get('checkout_request_id')
                request.session['last_transaction_id'] = result.get('data', {}).get('id')
            else:
                messages.error(request, f"❌ Failed: {result.get('error', 'Unknown error')}")

            return render(request, self.template_name, {
                'response': result,
                'phone_number': phone_number,
                'amount': amount,
                'account_reference': account_reference,
                'transaction_desc': transaction_desc,
            })

        except Exception as e:
            messages.error(request, f"❌ Error: {str(e)}")
            return render(request, self.template_name)


class CheckTransactionStatusView(View):
    """Test transaction status checking"""
    template_name = 'test_mpesa/check_status.html'

    def get(self, request):
        # Pre-fill with last checkout ID if available
        checkout_id = request.session.get('last_checkout_id', '')
        return render(request, self.template_name, {
            'checkout_id': checkout_id
        })

    def post(self, request):
        try:
            checkout_request_id = request.POST.get('checkout_request_id')

            if not checkout_request_id:
                messages.error(request, "❌ Checkout Request ID is required")
                return render(request, self.template_name)

            # Prepare API request
            api_url = request.build_absolute_uri('/api/check-status/')
            payload = {
                'checkout_request_id': checkout_request_id
            }

            # Make API request
            response = requests.post(
                api_url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )

            result = response.json()

            if response.status_code == 200 and result.get('success'):
                data = result.get('data', {})
                status = data.get('status', 'unknown')

                # Show appropriate message based on status
                if status == 'success':
                    messages.success(request, f"✅ Payment successful! Receipt: {data.get('transaction_id', 'N/A')}")
                elif status == 'pending':
                    messages.info(request, "⏳ Payment is still pending. Please check your phone.")
                elif status == 'failed':
                    messages.error(request, f"❌ Payment failed: {data.get('result_desc', 'Unknown reason')}")
                elif status == 'cancelled':
                    messages.warning(request, "⚠️ Payment was cancelled by user.")
                else:
                    messages.info(request, f"Status: {status}")
            else:
                messages.error(request, f"❌ Failed: {result.get('error', 'Unknown error')}")

            return render(request, self.template_name, {
                'response': result,
                'checkout_id': checkout_request_id
            })

        except Exception as e:
            messages.error(request, f"❌ Error: {str(e)}")
            return render(request, self.template_name)


class TransactionListView(View):
    """List all transactions"""
    template_name = 'test_mpesa/transactions.html'

    def get(self, request):
        try:
            # Get all transactions from API
            api_url = request.build_absolute_uri('/api/transactions/')

            # Get filter parameters
            status_filter = request.GET.get('status', '')
            if status_filter:
                api_url += f'?status={status_filter}'

            response = requests.get(
                api_url,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    data = result.get('data', {})
                    transactions = data.get('transactions', [])
                    total_count = data.get('count', 0)

                    # Get status counts for filter badges
                    status_counts = {}
                    for status in ['pending', 'success', 'failed', 'cancelled', 'timeout']:
                        status_response = requests.get(
                            request.build_absolute_uri(f'/api/transactions/?status={status}'),
                            headers={'Content-Type': 'application/json'},
                            timeout=30
                        )
                        if status_response.status_code == 200:
                            status_data = status_response.json()
                            if status_data.get('success'):
                                status_counts[status] = status_data.get('data', {}).get('count', 0)
                else:
                    transactions = []
                    total_count = 0
                    status_counts = {}
                    messages.warning(request, "Could not fetch transactions")
            else:
                transactions = []
                total_count = 0
                status_counts = {}
                messages.warning(request, f"API Error: {response.status_code}")

            # Get current filter for display
            current_filter = request.GET.get('status', 'all')

            return render(request, self.template_name, {
                'transactions': transactions,
                'total_count': total_count,
                'status_counts': status_counts,
                'current_filter': current_filter
            })

        except requests.exceptions.ConnectionError:
            messages.error(request, "❌ Could not connect to API. Make sure the server is running.")
            return render(request, self.template_name, {
                'transactions': [],
                'total_count': 0,
                'status_counts': {},
                'current_filter': 'all'
            })
        except Exception as e:
            messages.error(request, f"❌ Error: {str(e)}")
            return render(request, self.template_name, {
                'transactions': [],
                'total_count': 0,
                'status_counts': {},
                'current_filter': 'all'
            })

class TransactionDetailView(View):
    """View transaction details"""
    template_name = 'test_mpesa/transaction_detail.html'

    def get(self, request, transaction_id):
        try:
            # Get transaction from API
            api_url = request.build_absolute_uri(f'/api/transaction/{transaction_id}/')

            response = requests.get(
                api_url,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                transaction = result.get('data') if result.get('success') else None
            else:
                transaction = None
                messages.warning(request, "Transaction not found")

            return render(request, self.template_name, {
                'transaction': transaction
            })

        except Exception as e:
            messages.error(request, f"❌ Error: {str(e)}")
            return render(request, self.template_name, {
                'transaction': None
            })


class SearchTransactionView(View):
    """Search transactions by reference"""
    template_name = 'test_mpesa/search_transaction.html'

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        try:
            account_reference = request.POST.get('account_reference')

            if not account_reference:
                messages.error(request, "❌ Account Reference is required")
                return render(request, self.template_name)

            # Prepare API request
            api_url = request.build_absolute_uri(f'/api/transaction/{account_reference}/')

            response = requests.get(
                api_url,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                transactions = result.get('data', []) if result.get('success') else []

                if transactions:
                    messages.success(request, f"✅ Found {len(transactions)} transaction(s)")
                else:
                    messages.warning(request, "No transactions found for this reference")
            else:
                transactions = []
                messages.error(request, f"❌ Error: {response.text}")

            return render(request, self.template_name, {
                'transactions': transactions,
                'account_reference': account_reference
            })

        except Exception as e:
            messages.error(request, f"❌ Error: {str(e)}")
            return render(request, self.template_name)


class APIDocumentationView(View):
    """API Documentation page"""
    template_name = 'test_mpesa/api_documentation.html'

    def get(self, request):
        base_url = request.build_absolute_uri('/')
        context = {
            'base_url': base_url,
            'endpoints': [
                {
                    'method': 'POST',
                    'path': '/api/stk-push/',
                    'description': 'Initiate STK Push payment',
                    'request_body': {
                        'phone_number': '254712345678',
                        'amount': 100,
                        'account_reference': 'INV-12345',
                        'transaction_desc': 'Payment for invoice',
                        'metadata': '{"customer_id": 123}'
                    }
                },
                {
                    'method': 'POST',
                    'path': '/api/check-status/',
                    'description': 'Check transaction status',
                    'request_body': {
                        'checkout_request_id': 'ws_CO_123456789'
                    }
                },
                {
                    'method': 'GET',
                    'path': '/api/transaction/{account_reference}/',
                    'description': 'Get transaction by account reference'
                },
                {
                    'method': 'GET',
                    'path': '/api/transactions/',
                    'description': 'Get all transactions'
                }
            ]
        }
        return render(request, self.template_name, context)