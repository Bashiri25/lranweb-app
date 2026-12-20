from rest_framework import serializers
from .models import SellerProfile, Product, Order, OrderItem, PaymentTransaction

class SellerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellerProfile
        fields = ["seller_type", "store_name", "description", "is_active", "created_at"]
        read_only_fields = ["is_active", "created_at"]

class ProductSerializer(serializers.ModelSerializer):
    store_name = serializers.CharField(source="seller.store_name", read_only=True)
    seller_id = serializers.UUIDField(source="seller.user.public_id", read_only=True)
    class Meta:
        model = Product
        fields = ["public_id", "seller_id", "store_name", "title", "description", "category", "sku", "price_amount", "currency", "stock_quantity", "status", "created_at", "updated_at"]
        read_only_fields = ["public_id", "seller_id", "store_name", "status", "created_at", "updated_at"]

class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["product", "product_title", "unit_price", "quantity", "line_total"]
        read_only_fields = fields

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    class Meta:
        model = Order
        fields = ["public_id", "status", "total_amount", "currency", "shipping_name", "shipping_phone", "shipping_address", "shipping_postal_code", "items", "created_at"]
        read_only_fields = ["public_id", "status", "total_amount", "currency", "items", "created_at"]

class SellerOrderSerializer(serializers.ModelSerializer):
    items = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["public_id", "status", "total_amount", "currency", "shipping_name",
                  "shipping_phone", "shipping_address", "shipping_postal_code", "items", "created_at"]
        read_only_fields = fields

    def _seller_items(self, order):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return OrderItem.objects.none()
        return order.items.filter(seller__user=request.user)

    def get_items(self, order):
        return OrderItemSerializer(self._seller_items(order), many=True).data

    def get_total_amount(self, order):
        # فروشنده فقط جمع اقلام متعلق به فروشگاه خودش را می‌بیند.
        from django.db.models import Sum
        return self._seller_items(order).aggregate(total=Sum("line_total"))["total"] or 0


class PaymentTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentTransaction
        fields = ["public_id", "order", "amount", "currency", "provider", "status", "provider_reference", "failure_reason", "created_at", "updated_at"]
        read_only_fields = fields
