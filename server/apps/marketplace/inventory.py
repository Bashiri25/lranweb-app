from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import InventoryMovement, Product, ProductVariant, SellerProfile
from .store_access import store_has_permission


class InventoryMovementSerializer(serializers.ModelSerializer):
    product_public_id = serializers.UUIDField(source="product.public_id", read_only=True)
    product_title = serializers.CharField(source="product.title", read_only=True)
    variant_public_id = serializers.UUIDField(source="variant.public_id", read_only=True, allow_null=True)
    variant_title = serializers.CharField(source="variant.title", read_only=True, allow_null=True)
    order_public_id = serializers.UUIDField(source="order_item.order.public_id", read_only=True, allow_null=True)
    actor_name = serializers.CharField(source="actor.display_name", read_only=True)

    class Meta:
        model = InventoryMovement
        fields = [
            "id", "product_public_id", "product_title", "variant_public_id", "variant_title", "order_public_id", "actor_name",
            "quantity_delta", "quantity_before", "quantity_after",
            "reason", "note", "idempotency_key", "created_at",
        ]
        read_only_fields = fields


class StoreInventoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get_store(self, store_id):
        return get_object_or_404(SellerProfile, pk=store_id)

    def check_access(self, user, store):
        if not store_has_permission(user, store, "manage_inventory"):
            raise PermissionDenied("برای مدیریت موجودی این فروشگاه مجوز لازم را نداری.")

    def get(self, request, store_id):
        store = self.get_store(store_id)
        self.check_access(request.user, store)
        movements = InventoryMovement.objects.filter(seller=store).select_related(
            "product", "variant", "actor", "order_item__order"
        )[:200]
        return Response(InventoryMovementSerializer(movements, many=True).data)

    def post(self, request, store_id):
        store = self.get_store(store_id)
        self.check_access(request.user, store)

        product_id = request.data.get("product_public_id")
        variant_id = request.data.get("variant_public_id")
        if not product_id and not variant_id:
            raise ValidationError({"product_public_id": "شناسه محصول یا تنوع محصول الزامی است."})
        try:
            product_id = serializers.UUIDField().run_validation(product_id) if product_id else None
            variant_id = serializers.UUIDField().run_validation(variant_id) if variant_id else None
        except serializers.ValidationError:
            raise ValidationError({"product_public_id": "شناسه محصول یا تنوع معتبر نیست."})

        raw_delta = request.data.get("quantity_delta")
        if isinstance(raw_delta, bool):
            raise ValidationError({"quantity_delta": "مقدار تغییر موجودی معتبر نیست."})
        try:
            delta = int(raw_delta)
        except (TypeError, ValueError):
            raise ValidationError({"quantity_delta": "مقدار تغییر موجودی باید عدد صحیح باشد."})
        if delta == 0:
            raise ValidationError({"quantity_delta": "تغییر موجودی نمی‌تواند صفر باشد."})

        reason = request.data.get("reason")
        allowed_reasons = {value for value, _label in InventoryMovement.Reason.choices}
        if reason not in allowed_reasons:
            raise ValidationError({"reason": "علت تغییر موجودی معتبر نیست."})
        note = str(request.data.get("note", "")).strip()
        if len(note) > 500:
            raise ValidationError({"note": "توضیحات حداکثر ۵۰۰ نویسه است."})
        key = str(request.data.get("idempotency_key", "")).strip()
        if not key or len(key) > 100:
            raise ValidationError({"idempotency_key": "کلید یکتای درخواست الزامی است."})

        with transaction.atomic():
            variant = None
            if variant_id:
                variant = get_object_or_404(
                    ProductVariant.objects.select_for_update().select_related("product"),
                    public_id=variant_id, product__seller=store,
                )
                product = variant.product
                if product_id and str(product.public_id) != str(product_id):
                    raise ValidationError({"variant_public_id": "این تنوع متعلق به محصول اعلام‌شده نیست."})
            else:
                product = get_object_or_404(
                    Product.objects.select_for_update(), public_id=product_id, seller=store
                )
            previous = InventoryMovement.objects.filter(
                seller=store, idempotency_key=key
            ).first()
            if previous:
                if (previous.product_id != product.pk or previous.variant_id != (variant.pk if variant else None)
                    or previous.quantity_delta != delta or previous.reason != reason):
                    raise ValidationError({"idempotency_key": "این کلید قبلاً برای عملیات دیگری استفاده شده است."})
                return Response(InventoryMovementSerializer(previous).data, status=status.HTTP_200_OK)

            target = variant if variant else product
            before = target.stock_quantity
            after = before + delta
            if after < 0:
                raise ValidationError({"quantity_delta": "موجودی فروشگاه نمی‌تواند منفی شود."})
            target.stock_quantity = after
            target.save(update_fields=["stock_quantity", "updated_at"])
            try:
                movement = InventoryMovement.objects.create(
                    seller=store, product=product, variant=variant, actor=request.user,
                    quantity_delta=delta, quantity_before=before,
                    quantity_after=after, reason=reason, note=note,
                    idempotency_key=key,
                )
            except IntegrityError:
                raise ValidationError({"idempotency_key": "این عملیات قبلاً ثبت شده است."})

        return Response(InventoryMovementSerializer(movement).data, status=status.HTTP_201_CREATED)
