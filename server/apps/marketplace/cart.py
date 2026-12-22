from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CartItem, Product, ProductVariant, ShoppingCart


class CartItemSerializer(serializers.ModelSerializer):
    product_public_id = serializers.UUIDField(source="product.public_id", read_only=True)
    product_title = serializers.CharField(source="product.title", read_only=True)
    store_name = serializers.CharField(source="product.seller.store_name", read_only=True)
    variant_public_id = serializers.UUIDField(source="variant.public_id", read_only=True, allow_null=True)
    variant_title = serializers.CharField(source="variant.title", read_only=True, allow_null=True)
    unit_price = serializers.SerializerMethodField()
    available_stock = serializers.SerializerMethodField()
    is_available = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = [
            "id", "product_public_id", "product_title", "store_name",
            "variant_public_id", "variant_title", "quantity",
            "unit_price", "available_stock", "is_available",
            "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_unit_price(self, item):
        if item.variant_id and item.variant.price_amount is not None:
            return item.variant.price_amount
        return item.product.price_amount

    def get_available_stock(self, item):
        return item.variant.stock_quantity if item.variant_id else item.product.stock_quantity

    def get_is_available(self, item):
        product = item.product
        if not product.seller.is_active or product.status != Product.Status.ACTIVE:
            return False
        if item.variant_id:
            return item.variant.is_active and item.variant.stock_quantity >= item.quantity
        return not product.variants.exists() and product.stock_quantity >= item.quantity


class ShoppingCartView(APIView):
    permission_classes = [IsAuthenticated]

    def get_cart(self, user, *, lock=False):
        cart, _ = ShoppingCart.objects.get_or_create(user=user)
        if lock:
            cart = ShoppingCart.objects.select_for_update().get(pk=cart.pk)
        return cart

    def get(self, request):
        cart = self.get_cart(request.user)
        items = list(
            cart.items.select_related("product", "product__seller", "variant")
            .order_by("created_at", "pk")
        )
        serialized = CartItemSerializer(items, many=True).data
        subtotal = sum(
            row["unit_price"] * row["quantity"]
            for row in serialized if row["is_available"]
        )
        return Response({
            "items": serialized,
            "item_count": sum(item.quantity for item in items),
            "available_subtotal_amount": subtotal,
            "currency": "IRR",
            "updated_at": cart.updated_at,
        })


class ShoppingCartItemView(APIView):
    permission_classes = [IsAuthenticated]

    def get_cart(self, user, *, lock=False):
        cart, _ = ShoppingCart.objects.get_or_create(user=user)
        if lock:
            cart = ShoppingCart.objects.select_for_update().get(pk=cart.pk)
        return cart

    @transaction.atomic
    def post(self, request):
        try:
            product_id = serializers.UUIDField().run_validation(request.data.get("product_public_id"))
            variant_id = (
                serializers.UUIDField().run_validation(request.data.get("variant_public_id"))
                if request.data.get("variant_public_id") else None
            )
            raw_quantity = request.data.get("quantity", 1)
            quantity = int(raw_quantity)
        except (serializers.ValidationError, TypeError, ValueError):
            raise ValidationError({"detail": "شناسه محصول، تنوع یا تعداد معتبر نیست."})
        if isinstance(raw_quantity, bool) or quantity < 1 or quantity > 100:
            raise ValidationError({"quantity": "تعداد باید بین ۱ تا ۱۰۰ باشد."})

        cart = self.get_cart(request.user, lock=True)
        product = get_object_or_404(
            Product.objects.select_for_update().select_related("seller"),
            public_id=product_id, status=Product.Status.ACTIVE, seller__is_active=True,
        )
        variant = None
        if variant_id:
            variant = get_object_or_404(
                ProductVariant.objects.select_for_update(),
                public_id=variant_id, product=product, is_active=True,
            )
        elif product.variants.exists():
            raise ValidationError({"variant_public_id": "برای این محصول باید یک تنوع انتخاب کنی."})

        target = variant if variant else product
        existing = CartItem.objects.select_for_update().filter(
            cart=cart, product=product, variant=variant,
        ).first()
        new_quantity = quantity + (existing.quantity if existing else 0)
        if new_quantity > 100 or new_quantity > target.stock_quantity:
            raise ValidationError({"quantity": "تعداد درخواستی از موجودی قابل خرید بیشتر است."})

        created = existing is None
        if existing:
            existing.quantity = new_quantity
            existing.save(update_fields=["quantity", "updated_at"])
            item = existing
        else:
            try:
                item = CartItem.objects.create(
                    cart=cart, product=product, variant=variant, quantity=quantity,
                )
            except IntegrityError:
                raise ValidationError({"items": "این قلم هم‌زمان در سبد تغییر کرده است؛ دوباره تلاش کن."})
        cart.save(update_fields=["updated_at"])
        return Response(
            CartItemSerializer(item).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @transaction.atomic
    def patch(self, request, item_id):
        cart = self.get_cart(request.user, lock=True)
        item = get_object_or_404(
            CartItem.objects.select_for_update(of=("self",)).select_related(
                "product", "product__seller", "variant"
            ),
            pk=item_id, cart=cart,
        )
        raw_quantity = request.data.get("quantity")
        try:
            quantity = int(raw_quantity)
        except (TypeError, ValueError):
            raise ValidationError({"quantity": "تعداد معتبر نیست."})
        if isinstance(raw_quantity, bool) or quantity < 1 or quantity > 100:
            raise ValidationError({"quantity": "تعداد باید بین ۱ تا ۱۰۰ باشد."})
        if not item.product.seller.is_active or item.product.status != Product.Status.ACTIVE:
            raise ValidationError({"item": "این محصول دیگر قابل سفارش نیست."})
        if item.variant_id:
            if not item.variant.is_active:
                raise ValidationError({"item": "این تنوع دیگر فعال نیست."})
            target = item.variant
        else:
            if item.product.variants.exists():
                raise ValidationError({"item": "این محصول اکنون تنوع دارد؛ قلم قدیمی را حذف و تنوع را دوباره انتخاب کن."})
            target = item.product
        if quantity > target.stock_quantity:
            raise ValidationError({"quantity": "موجودی فعلی برای این تعداد کافی نیست."})
        item.quantity = quantity
        item.save(update_fields=["quantity", "updated_at"])
        cart.save(update_fields=["updated_at"])
        return Response(CartItemSerializer(item).data)

    @transaction.atomic
    def delete(self, request, item_id):
        cart = self.get_cart(request.user, lock=True)
        item = get_object_or_404(CartItem, pk=item_id, cart=cart)
        item.delete()
        cart.save(update_fields=["updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)
