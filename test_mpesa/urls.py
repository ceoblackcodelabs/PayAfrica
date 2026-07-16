from django.urls import path
from . import views

app_name = 'test_mpesa'

urlpatterns = [
    # Dashboard
    path('', views.TestDashboardView.as_view(), name='dashboard'),

    # Test APIs
    path('test/stk-push/', views.InitiateSTKPushView.as_view(), name='test_stk_push'),
    path('test/check-status/', views.CheckTransactionStatusView.as_view(), name='test_check_status'),
    path('test/transactions/', views.TransactionListView.as_view(), name='test_transactions'),
    path('test/transaction/<str:transaction_id>/', views.TransactionDetailView.as_view(), name='test_transaction_detail'),
    path('test/search/', views.SearchTransactionView.as_view(), name='test_search_transaction'),

    # Documentation
    path('docs/', views.APIDocumentationView.as_view(), name='api_documentation'),
]