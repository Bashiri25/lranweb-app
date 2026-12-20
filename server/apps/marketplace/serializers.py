from rest_framework import serializers
from django.db.models import Q
from django.conf import settings
from django.utils import timezone
from .models import SellerProfile, Product, ProductVariant, Order, OrderItem, PaymentTransaction, StoreDiscountCode, StoreMembership

class SellerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellerProfile
        fields = ["id", "slug", "seller_type", "store_name", "description", "is_active", "created_at"]
        read_only_fields = ["id", "slug", "is_active", "created_at"]

class ProductVariantPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = ["public_id", "title", "sku", "attributes", "price_amount", "stock_quantity"]
        read_only_fields = fields


class ProductSerializer(serializers.ModelSerializer):
    variants = serializers.SerializerMethodField()
    store_name = serializers.CharField(source="seller.store_name", read_only=True)
    store_id = serializers.IntegerField(source="seller.id", read_only=True)
    seller_id = serializers.UUIDField(source="seller.user.public_id", read_only=True)
    target_store_id = serializers.IntegerField(write_only=True, required=False)
    class Meta:
        model = Product
        fields = ["public_id", "seller_id", "store_id", "target_store_id", "store_name", "title", "description", "category", "sku", "price_amount", "currency", "stock_quantity", "variants", "status", "created_at", "updated_at"]
        read_only_fields = ["public_id", "seller_id", "store_id", "store_name", "status", "created_at", "updated_at"]

    def validate(self, attrs):
        if "stock_quantity" in self.initial_data:
            raise serializers.ValidationError({"stock_quantity": "موجودی اولیه و تغییرات آن باید از مسیر گردش موجودی ثبت شوند."})
        if self.instance is not None and "target_store_id" in attrs:
            raise serializers.ValidationError({"target_store_id": "انتقال محصول بین فروشگاه‌ها از این مسیر مجاز نیست."})
        if self.instance is not None and "stock_quantity" in attrs:
            raise serializers.ValidationError({"stock_quantity": "برای تغییر موجودی از مسیر گردش موجودی فروشگاه استفاده کن."})
        return attrs


class OrderItemSerializer(serializers.ModelSerializer):
    variant_public_id = serializers.UUIDField(source="variant.public_id", read_only=True, allow_null=True)
    variant_title = serializers.CharField(read_only=True)

    class Meta:
        model = OrderItem
        fields = ["product", "product_title", "variant_public_id", "variant_title",
                  "unit_price", "quantity", "line_total"]
        read_only_fields = fields

class SellerOrderSerializer(serializers.ModelSerializer):
    items = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["public_id", "status", "payment_expires_at", "total_amount", "currency", "shipping_name",
                  "shipping_phone", "shipping_address", "shipping_postal_code", "items", "created_at"]
        read_only_fields = fields

    def get_items(self, order):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return []
        managed_store_ids = [
            membership.seller_id
            for membership in StoreMembership.objects.filter(
                user=request.user, is_active=True
            )
            if "manage_orders" in membership.permissions
        ]
        seller_items = order.items.filter(
            Q(seller__user=request.user) | Q(seller_id__in=managed_store_ids)
        ).distinct()
        return OrderItemSerializer(seller_items, many=True).data


class PaymentTransactionSerializer(serializers.ModelSerializer):
    payment_url = serializers.SerializerMethodField()

    class Meta:
        model = PaymentTransaction
        fields = ["public_id", "order", "amount", "currency", "provider", "status",
                  "provider_reference", "payment_url", "failure_reason",
                  "created_at", "updated_at"]
        read_only_fields = fields

    def get_payment_url(self, payment):
        if (
            payment.provider != "zarinpal"
            or not payment.provider_authority
            or payment.status != PaymentTransaction.Status.PENDING
        ):
            return None
        host = "https://sandbox.zarinpal.com" if settings.ZARINPAL_SANDBOX else "https://www.zarinpal.com"
        return f"{host}/pg/StartPay/{payment.provider_authority}"


class StoreDiscountCodeSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.store_name", read_only=True, allow_null=True)
    store_id = serializers.IntegerField(source="seller.id", read_only=True, allow_null=True)
    issuer = serializers.CharField(read_only=True)
    is_exhausted = serializers.BooleanField(read_only=True)
    deleted_at = serializers.DateTimeField(read_only=True)
    target_store_id = serializers.IntegerField(write_only=True, required=False)
    products = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Product.objects.all(), required=False
    )

    class Meta:
        model = StoreDiscountCode
        fields = [
            "id", "seller_name", "store_id", "issuer", "is_exhausted", "deleted_at", "target_store_id", "code", "discount_type", "value",
            "max_discount_amount", "minimum_order_amount", "starts_at",
            "ends_at", "usage_limit", "per_user_limit", "usage_count",
            "applies_to_all_products", "products", "is_active", "created_at",
        ]
        read_only_fields = ["id", "seller_name", "store_id", "usage_count", "created_at"]

    def validate_code(self, value):
        code = value.strip().upper()
        if not code or len(code) > 40 or not code.replace("-", "").replace("_", "").isalnum():
            raise serializers.ValidationError("کد باید فقط شامل حروف، اعداد، خط تیره یا زیرخط باشد.")
        duplicates = StoreDiscountCode.objects.filter(code=code, is_active=True, is_exhausted=False, deleted_at__isnull=True)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError("این کد تخفیف در حال حاضر رزرو شده است و امکان ثبت کد تکراری وجود ندارد.")
        return code

    def validate(self, attrs):
        discount_type = attrs.get("discount_type", getattr(self.instance, "discount_type", None))
        value = attrs.get("value", getattr(self.instance, "value", None))
        starts_at = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        ends_at = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        per_user_limit = attrs.get("per_user_limit", getattr(self.instance, "per_user_limit", 1))
        if discount_type == StoreDiscountCode.DiscountType.PERCENT and value is not None and value > 100:
            raise serializers.ValidationError({"value": "درصد تخفیف نمی‌تواند بیشتر از ۱۰۰ باشد."})
        if value is not None and value <= 0:
            raise serializers.ValidationError({"value": "مقدار تخفیف باید بیشتر از صفر باشد."})
        if starts_at and ends_at and ends_at <= starts_at:
            raise serializers.ValidationError({"ends_at": "زمان پایان باید بعد از زمان شروع باشد."})
        if per_user_limit < 1:
            raise serializers.ValidationError({"per_user_limit": "محدودیت هر کاربر باید حداقل یک باشد."})
        return attrs


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    discount_code_text = serializers.CharField(source="discount_code.code", read_only=True)
    applied_discount_codes = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["public_id", "status", "payment_expires_at", "subtotal_amount", "discount_amount", "discount_code_text",
                  "applied_discount_codes", "total_amount", "currency", "shipping_name", "shipping_phone",
                  "shipping_address", "shipping_postal_code", "items", "created_at"]
        read_only_fields = fields

    def get_applied_discount_codes(self, order):
        return [
            {
                "code": redemption.discount_code.code,
                "issuer": redemption.discount_code.issuer,
                "store_name": redemption.discount_code.seller.store_name if redemption.discount_code.seller_id else "پلتفرم",
                "discount_amount": redemption.discount_amount,
            }
            for redemption in order.discount_redemptions.select_related("discount_code", "discount_code__seller").all()
        ]


class PublicStoreProductSerializer(serializers.ModelSerializer):
    variants = serializers.SerializerMethodField()
    class Meta:
        model = Product
        fields = ["public_id", "title", "description", "category", "sku",
                  "price_amount", "currency", "stock_quantity", "variants", "created_at"]
        read_only_fields = fields

    def get_variants(self, product):
        variants = product.variants.filter(is_active=True, stock_quantity__gt=0)
        return ProductVariantPublicSerializer(variants, many=True).data


class PublicStoreSerializer(serializers.ModelSerializer):
    products = serializers.SerializerMethodField()

    class Meta:
        model = SellerProfile
        fields = ["slug", "store_name", "description", "created_at", "products"]
        read_only_fields = fields

    def get_products(self, store):
        products = store.products.filter(
            status=Product.Status.ACTIVE
        ).filter(Q(stock_quantity__gt=0, variants__isnull=True) | Q(variants__is_active=True, variants__stock_quantity__gt=0)).distinct().order_by("-created_at")
        return PublicStoreProductSerializer(products, many=True).data
