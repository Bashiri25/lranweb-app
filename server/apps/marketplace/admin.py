from django.contrib import admin
from .models import SellerProfile, Product, Order, OrderItem, PaymentTransaction


admin.site.register(SellerProfile)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    """Payment records are an audit ledger, not editable payment controls."""

    list_display = (
        "public_id", "order", "buyer", "amount", "currency",
        "provider", "status", "created_at",
    )
    list_filter = ("status", "provider", "currency", "created_at")
    search_fields = ("public_id", "provider_reference", "idempotency_key")
    ordering = ("-created_at",)
    readonly_fields = (
        "public_id", "order", "buyer", "amount", "currency", "provider",
        "status", "idempotency_key", "provider_reference", "failure_reason",
        "created_at", "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
