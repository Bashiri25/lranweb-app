from django.contrib import admin
from .models import SellerProfile, Product, Order, OrderItem, PaymentTransaction


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ("store_name", "seller_type", "is_active", "created_at")
    list_filter = ("seller_type", "is_active", "created_at")
    search_fields = ("store_name",)
    readonly_fields = ("created_at",)
    autocomplete_fields = ("user",)
    fields = ("user", "store_name", "seller_type", "description", "is_active", "created_at")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("title", "seller", "category", "price_amount", "stock_quantity", "status", "created_at")
    list_filter = ("status", "category", "created_at")
    search_fields = ("title", "category", "sku", "seller__store_name")
    readonly_fields = ("public_id", "created_at", "updated_at")
    fields = ("public_id", "seller", "title", "description", "category", "sku",
              "price_amount", "currency", "stock_quantity", "status", "created_at", "updated_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("public_id", "status", "total_amount", "currency", "created_at")
    list_filter = ("status", "currency", "created_at")
    search_fields = ("public_id",)
    readonly_fields = tuple(field.name for field in Order._meta.fields)
    date_hierarchy = "created_at"

    def get_fields(self, request, obj=None):
        if request.user.is_superuser:
            return tuple(field.name for field in Order._meta.fields)
        # اطلاعات گیرنده و نشانی ارسال برای کارکنان عادی نمایش داده نمی‌شود.
        return ("public_id", "status", "total_amount", "currency", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("product_title", "seller", "quantity", "unit_price", "line_total")
    search_fields = ("product_title", "seller__store_name")
    readonly_fields = tuple(field.name for field in OrderItem._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ("public_id", "status", "amount", "currency", "provider", "created_at")
    list_filter = ("status", "provider", "currency", "created_at")
    search_fields = ("public_id", "order__public_id")
    readonly_fields = tuple(field.name for field in PaymentTransaction._meta.fields)
    date_hierarchy = "created_at"

    def get_fields(self, request, obj=None):
        if request.user.is_superuser:
            return tuple(field.name for field in PaymentTransaction._meta.fields)
        return ("public_id", "amount", "currency", "status", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
