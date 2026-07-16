from django.contrib import admin
from .models import MpesaTransaction

@admin.register(MpesaTransaction)
class MpesaTransactionAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'phone_number', 'amount', 'account_reference',
        'status', 'checkout_request_id', 'created_at'
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['phone_number', 'checkout_request_id', 'transaction_id', 'account_reference']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Transaction Details', {
            'fields': ('phone_number', 'amount', 'account_reference', 'transaction_desc')
        }),
        ('M-Pesa Details', {
            'fields': ('checkout_request_id', 'merchant_request_id', 'response_code', 'response_description')
        }),
        ('Callback Data', {
            'fields': ('result_code', 'result_desc', 'transaction_id')
        }),
        ('Status', {
            'fields': ('status', 'created_at', 'updated_at', 'callback_received_at')
        }),
        ('Metadata', {
            'fields': ('metadata',)
        }),
    )