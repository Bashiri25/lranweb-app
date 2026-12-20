from django.contrib import admin

from .models import (
    SellerProfile, Product, Order, OrderItem, PaymentTransaction,
    StoreDiscountCode, StoreDiscountRedemption, PaymentCapture,
    SellerPaymentAllocation,
)

admin.site.register(SellerProfile)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(PaymentTransaction)
@admin.register(StoreDiscountCode)
class StoreDiscountCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "issuer", "seller", "usage_count", "usage_limit", "is_active", "is_exhausted", "starts_at", "ends_at")
    list_filter = ("issuer", "is_active", "is_exhausted")
    search_fields = ("code", "seller__store_name")
    readonly_fields = ("usage_count", "is_exhausted", "deleted_at", "created_at")

admin.site.register(StoreDiscountRedemption)
@admin.register(PaymentCapture)
class PaymentCaptureAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "provider", "provider_reference", "amount", "currency", "verified_at")
    readonly_fields = ("transaction", "order", "provider", "provider_reference", "amount", "currency", "verified_at", "created_at")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SellerPaymentAllocation)
class SellerPaymentAllocationAdmin(admin.ModelAdmin):
    list_display = ("id", "capture", "seller", "subtotal_amount", "discount_amount", "platform_discount_amount", "seller_payable_amount", "net_paid_amount")
    readonly_fields = ("capture", "seller", "subtotal_amount", "discount_amount", "platform_discount_amount", "seller_payable_amount", "net_paid_amount")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
