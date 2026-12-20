from django.contrib import admin
from .models import SellerProfile, Product, Order, OrderItem, PaymentTransaction, SellerSettlement, PlatformRevenueEntry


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


@admin.register(SellerSettlement)
class SellerSettlementAdmin(admin.ModelAdmin):
    list_display = ("public_id", "seller", "order", "net_amount", "currency", "status", "paid_at")
    list_filter = ("status", "currency", "created_at")
    search_fields = ("public_id", "payout_reference", "seller__store_name")
    readonly_fields = (
        "public_id", "order", "seller", "gross_amount", "discount_amount",
        "commission_amount", "net_amount", "currency", "status",
        "payout_reference", "paid_at", "created_at", "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformRevenueEntry)
class PlatformRevenueEntryAdmin(admin.ModelAdmin):
    list_display = ("public_id", "order", "commission_amount", "currency", "created_at")
    list_filter = ("currency", "created_at")
    readonly_fields = ("public_id", "order", "commission_amount", "currency", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
