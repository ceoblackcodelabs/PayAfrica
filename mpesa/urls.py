from django.urls import path
from . import views

app_name = 'mpesa'

urlpatterns = [
    # API Endpoints
    path('api/stk-push/', views.initiate_stk_push_api, name='initiate_stk_push'),
    path('api/check-status/', views.check_transaction_status_api, name='check_transaction_status'),
    path('api/transaction/<str:account_reference>/', views.get_transaction_by_reference, name='get_transaction_by_reference'),
    path('api/transactions/', views.get_all_transactions, name='get_all_transactions'),  # Add this line

    # Callback endpoint (must match MPESA_CALLBACK_URL)
    path('mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
]