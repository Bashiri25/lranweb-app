from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Product, ProductVariant, SellerProfile
from .store_access import store_has_permission


class ProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = [
            "public_id", "title", "sku", "attributes", "price_amount",
            "stock_quantity", "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["public_id", "stock_quantity", "created_at", "updated_at"]

    def validate_attributes(self, value):
        if not isinstance(value, dict) or len(value) > 30:
            raise serializers.ValidationError("ویژگی‌های تنوع باید یک شیء معتبر با حداکثر ۳۰ مورد باشند.")
        if any(not isinstance(k, str) or not isinstance(v, (str, int, float, bool)) for k, v in value.items()):
            raise serializers.ValidationError("مقدار هر ویژگی باید ساده و قابل نمایش باشد.")
        if any(len(k) > 60 or len(str(v)) > 120 for k, v in value.items()):
            raise serializers.ValidationError("نام یا مقدار یکی از ویژگی‌ها بیش از حد طولانی است.")
        return value


class StoreProductVariantsView(generics.ListCreateAPIView):
    serializer_class = ProductVariantSerializer
    permission_classes = [IsAuthenticated]

    def get_product(self):
        store = get_object_or_404(SellerProfile, pk=self.kwargs["store_id"])
        product = get_object_or_404(Product, public_id=self.kwargs["product_id"], seller=store)
        self.store = store
        return product

    def get_queryset(self):
        product = self.get_product()
        if not store_has_permission(self.request.user, self.store, "view_products"):
            raise PermissionDenied("برای مشاهده تنوع‌های محصول مجوز لازم را نداری.")
        return ProductVariant.objects.filter(product=product)

    def perform_create(self, serializer):
        product = self.get_product()
        if not store_has_permission(self.request.user, self.store, "manage_products"):
            raise PermissionDenied("برای مدیریت تنوع‌های محصول مجوز لازم را نداری.")
        serializer.save(product=product)


class StoreProductVariantDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = ProductVariantSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "public_id"
    lookup_url_kwarg = "variant_id"

    def get_queryset(self):
        store = get_object_or_404(SellerProfile, pk=self.kwargs["store_id"])
        product = get_object_or_404(Product, public_id=self.kwargs["product_id"], seller=store)
        if not store_has_permission(self.request.user, store, "view_products"):
            raise PermissionDenied("برای مشاهده تنوع‌های محصول مجوز لازم را نداری.")
        self.store = store
        return ProductVariant.objects.filter(product=product)

    def update(self, request, *args, **kwargs):
        if not store_has_permission(request.user, self.get_store(), "manage_products"):
            raise PermissionDenied("برای ویرایش تنوع‌های محصول مجوز لازم را نداری.")
        if "stock_quantity" in request.data:
            raise serializers.ValidationError({"stock_quantity": "موجودی فقط از مسیر گردش موجودی قابل تغییر است."})
        return super().update(request, *args, **kwargs)

    def get_store(self):
        return get_object_or_404(SellerProfile, pk=self.kwargs["store_id"])
