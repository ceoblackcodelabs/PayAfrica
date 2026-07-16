from django.db import models
from django.utils import timezone

class MpesaTransaction(models.Model):
    """
    Model to track M-Pesa STK Push transactions
    """

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('timeout', 'Timeout'),
    ]

    # Transaction details
    phone_number = models.CharField(max_length=15, db_index=True)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    account_reference = models.CharField(max_length=20, db_index=True)
    transaction_desc = models.CharField(max_length=50)

    # M-Pesa specific fields
    checkout_request_id = models.CharField(max_length=100, unique=True, db_index=True, null=True, blank=True)
    merchant_request_id = models.CharField(max_length=100, null=True, blank=True)
    response_code = models.CharField(max_length=10, null=True, blank=True)
    response_description = models.TextField(null=True, blank=True)

    # Callback data
    result_code = models.CharField(max_length=10, null=True, blank=True)
    result_desc = models.TextField(null=True, blank=True)
    transaction_id = models.CharField(max_length=50, null=True, blank=True, db_index=True)

    # Metadata
    metadata = models.JSONField(default=dict, blank=True)

    # Status and timestamps
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    callback_received_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'M-Pesa Transaction'
        verbose_name_plural = 'M-Pesa Transactions'
        indexes = [
            models.Index(fields=['checkout_request_id']),
            models.Index(fields=['phone_number']),
            models.Index(fields=['account_reference']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.phone_number} - KES {self.amount} - {self.status}"

    def mark_success(self, transaction_id=None):
        """Mark transaction as successful"""
        self.status = 'success'
        if transaction_id:
            self.transaction_id = transaction_id
        self.save(update_fields=['status', 'transaction_id', 'updated_at'])

    def mark_failed(self, result_desc=None):
        """Mark transaction as failed"""
        self.status = 'failed'
        if result_desc:
            self.result_desc = result_desc
        self.save(update_fields=['status', 'result_desc', 'updated_at'])

    def mark_cancelled(self, result_desc=None):
        """Mark transaction as cancelled"""
        self.status = 'cancelled'
        if result_desc:
            self.result_desc = result_desc
        self.save(update_fields=['status', 'result_desc', 'updated_at'])

    def mark_timeout(self):
        """Mark transaction as timeout"""
        self.status = 'timeout'
        self.save(update_fields=['status', 'updated_at'])