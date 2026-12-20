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
    variant_public_id = serializers.UUIDField(source="variant.public_id", read_only=True, allow_null=True)
    variant_title = serializers.CharField(source="variant.title", read_only=True, allow_null=True)
    unit_price = serializers.SerializerMethodField()
    available_stock = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = [
            "id", "product_public_id", "product_title", "variant_public_id",
            "variant_title", "quantity", "unit_price", "available_stock",
            "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_unit_price(self, item):
        if item.variant_id and item.variant.price_amount is not None:
            return item.variant.price_amount
        return item.product.price_amount

    def get_available_stock(self, item):
        return item.variant.stock_quantity if item.variant_id else item.product.stock_quantity


class ShoppingCartView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart, _ = ShoppingCart.objects.get_or_create(user=request.user)
        items = cart.items.select_related("product", "variant").all()
        return Response({
            "items": CartItemSerializer(items, many=True).data,
            "updated_at": cart.updated_at,
        })


class ShoppingCartItemView(APIView):
    permission_classes = [IsAuthenticated]

    def get_cart(self, user, *, lock=False):
        cart, _ = ShoppingCart.objects.get_or_create(user=user)
        if lock:
            return ShoppingCart.objects.select_for_update().get(pk=cart.pk)
        return cart

    def _resolve_stock_target(self, product, variant_id=None):
        has_variants = product.variants.exists()
        if has_variants and not variant_id:
            raise ValidationError({"variant_public_id": "برای این محصول باید یک تنوع انتخاب شود."})
        if variant_id:
            variant = get_object_or_404(
                ProductVariant.objects.select_for_update(),
                public_id=variant_id, product=product, is_active=True,
            )
            return variant
        return product

    @transaction.atomic
    def post(self, request):
        product_id = request.data.get("product_public_id")
        variant_id = request.data.get("variant_public_id")
        try:
            product = Product.objects.select_for_update().get(
                public_id=product_id, status=Product.Status.ACTIVE, seller__is_active=True,
            )
        except (Product.DoesNotExist, ValueError, TypeError):
            raise ValidationError({"product_public_id": "محصول فعال پیدا نشد."})
        try:
            quantity = int(request.data.get("quantity", 1))
        except (TypeError, ValueError):
            raise ValidationError({"quantity": "تعداد معتبر نیست."})
        if isinstance(request.data.get("quantity", 1), bool) or quantity < 1 or quantity > 100:
            raise ValidationError({"quantity": "تعداد باید بین ۱ تا ۱۰۰ باشد."})

        target = self._resolve_stock_target(product, variant_id)
        cart = self.get_cart(request.user, lock=True)
        filters = {"cart": cart, "product": product, "variant": target if isinstance(target, ProductVariant) else None}
        item = CartItem.objects.select_for_update().filter(**filters).first()
        new_quantity = quantity + (item.quantity if item else 0)
        if new_quantity > target.stock_quantity:
            raise ValidationError({"quantity": "موجودی فعلی برای این تعداد کافی نیست."})
        if item:
            item.quantity = new_quantity
            item.save(update_fields=["quantity", "updated_at"])
        else:
            try:
                item = CartItem.objects.create(**filters, quantity=quantity)
            except IntegrityError:
                raise ValidationError({"items": "این قلم هم‌زمان در سبد تغییر کرده است؛ دوباره تلاش کن."})
        cart.save(update_fields=["updated_at"])
        return Response(CartItemSerializer(item).data, status=status.HTTP_200_OK if item.pk and item.created_at != item.updated_at else status.HTTP_201_CREATED)

    @transaction.atomic
    def patch(self, request, item_id):
        cart = self.get_cart(request.user, lock=True)
        item = get_object_or_404(
            CartItem.objects.select_for_update().select_related("product", "variant"),
            pk=item_id, cart=cart,
        )
        try:
            quantity = int(request.data.get("quantity"))
        except (TypeError, ValueError):
            raise ValidationError({"quantity": "تعداد معتبر نیست."})
        if isinstance(request.data.get("quantity"), bool) or quantity < 1 or quantity > 100:
            raise ValidationError({"quantity": "تعداد باید بین ۱ تا ۱۰۰ باشد."})
        target = item.variant if item.variant_id else item.product
        if not item.product.seller.is_active or item.product.status != Product.Status.ACTIVE or (item.variant_id and not item.variant.is_active):
            raise ValidationError({"item": "این محصول یا تنوع دیگر قابل سفارش نیست."})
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
