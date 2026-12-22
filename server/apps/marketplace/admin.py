from django.contrib import admin

from .models import (
    SellerProfile, Product, Order, OrderItem, PaymentTransaction,
    StoreDiscountCode, StoreDiscountRedemption, PaymentCapture,
    SellerPaymentAllocation, PlatformCommissionRule, PlatformSubscriptionPlan,
    PlatformChangeRequest, PlatformChangeDecision, PlatformAdminAccount, PlatformAdminGrant,
    PlatformEmployeeRequest, PlatformEmployeeRequestDecision,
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
    readonly_fields = tuple(field.name for field in StoreDiscountCode._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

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
    list_display = ("id", "capture", "seller", "subtotal_amount", "discount_amount", "platform_discount_amount", "seller_payable_amount", "commission_amount", "seller_receivable_amount", "commission_status", "net_paid_amount")
    readonly_fields = ("capture", "seller", "subtotal_amount", "discount_amount", "platform_discount_amount", "seller_payable_amount", "commission_amount", "seller_receivable_amount", "commission_status", "net_paid_amount")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformCommissionRule)
class PlatformCommissionRuleAdmin(admin.ModelAdmin):
    list_display = ("scope", "category_key", "seller", "rate_bps", "version", "is_active", "effective_from", "effective_until")
    readonly_fields = tuple(field.name for field in PlatformCommissionRule._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformSubscriptionPlan)
class PlatformSubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "price_amount", "duration_days", "version", "is_active")
    readonly_fields = tuple(field.name for field in PlatformSubscriptionPlan._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformChangeRequest)
class PlatformChangeRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "category", "action", "status", "requested_by", "approved_by", "requested_at", "reviewed_at")
    readonly_fields = tuple(field.name for field in PlatformChangeRequest._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformChangeDecision)
class PlatformChangeDecisionAdmin(admin.ModelAdmin):
    list_display = ("request", "actor", "decision", "created_at")
    readonly_fields = ("request", "actor", "decision", "note", "created_at")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


for model in (Order, OrderItem, PaymentTransaction, StoreDiscountRedemption):
    admin.site.unregister(model)


@admin.register(Order)
class OrderAuditAdmin(admin.ModelAdmin):
    list_display = ("public_id", "buyer", "status", "subtotal_amount", "discount_amount", "total_amount", "created_at")
    readonly_fields = tuple(field.name for field in Order._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrderItem)
class OrderItemAuditAdmin(admin.ModelAdmin):
    list_display = ("order", "seller", "product_title", "quantity", "line_total", "commission_rate_bps", "commission_amount", "commission_status")
    readonly_fields = tuple(field.name for field in OrderItem._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PaymentTransaction)
class PaymentTransactionAuditAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "buyer", "provider", "amount", "status", "created_at")
    readonly_fields = tuple(field.name for field in PaymentTransaction._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StoreDiscountRedemption)
class StoreDiscountRedemptionAuditAdmin(admin.ModelAdmin):
    list_display = ("discount_code", "user", "order", "discount_amount", "is_released", "created_at")
    readonly_fields = tuple(field.name for field in StoreDiscountRedemption._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformAdminAccount)
class PlatformAdminAccountAdmin(admin.ModelAdmin):
    list_display = ("slot", "user", "display_name", "is_active", "created_at")
    readonly_fields = tuple(field.name for field in PlatformAdminAccount._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformAdminGrant)
class PlatformAdminGrantAdmin(admin.ModelAdmin):
    list_display = ("user", "permission_code", "granted_by", "granted_at", "revoked_by", "revoked_at")
    readonly_fields = tuple(field.name for field in PlatformAdminGrant._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformEmployeeRequest)
class PlatformEmployeeRequestAdmin(admin.ModelAdmin):
    list_display = ("created_at", "submitted_by", "category", "priority", "status", "decided_by", "decided_at")
    list_filter = ("category", "priority", "status", "created_at")
    search_fields = ("subject", "body", "submitted_by__username", "submitted_by__email")
    readonly_fields = tuple(field.name for field in PlatformEmployeeRequest._meta.fields)
    ordering = ("-created_at",)

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformEmployeeRequestDecision)
class PlatformEmployeeRequestDecisionAdmin(admin.ModelAdmin):
    list_display = ("created_at", "request", "actor", "decision")
    list_filter = ("decision", "created_at")
    search_fields = ("request__subject", "actor__username")
    readonly_fields = tuple(field.name for field in PlatformEmployeeRequestDecision._meta.fields)
    ordering = ("-created_at",)

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
