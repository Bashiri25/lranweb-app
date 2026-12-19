from django.db import transaction
from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import SellerProfile, Product, Order, OrderItem
from .serializers import SellerProfileSerializer, ProductSerializer, OrderSerializer

class MySellerProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = SellerProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_object(self):
        profile, _ = SellerProfile.objects.get_or_create(
            user=self.request.user,
            defaults={"store_name": self.request.user.display_name or self.request.user.username}
        )
        return profile

class ProductListCreateView(generics.ListCreateAPIView):
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    def get_queryset(self):
        qs = Product.objects.select_related("seller", "seller__user").filter(status=Product.Status.ACTIVE, seller__is_active=True, stock_quantity__gt=0)
        if self.request.user.is_authenticated:
            qs = qs | Product.objects.filter(seller__user=self.request.user)
        category, q = self.request.query_params.get("category"), self.request.query_params.get("q")
        if category: qs = qs.filter(category__iexact=category)
        if q: qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        return qs.distinct()
    def perform_create(self, serializer):
        seller, _ = SellerProfile.objects.get_or_create(
            user=self.request.user,
            defaults={"store_name": self.request.user.display_name or self.request.user.username}
        )
        serializer.save(seller=seller)

class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"
    def get_queryset(self):
        return Product.objects.select_related("seller", "seller__user")
    def get_object(self):
        obj = super().get_object()
        if obj.seller.user_id != self.request.user.id:
            if self.request.method not in permissions.SAFE_METHODS or obj.status != Product.Status.ACTIVE:
                raise PermissionDenied("به این محصول دسترسی نداری.")
        return obj

class ProductPublishView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try: product = Product.objects.get(public_id=public_id, seller__user=request.user)
        except Product.DoesNotExist: return Response({"detail": "محصول پیدا نشد."}, status=404)
        seller = product.seller
        if not seller.is_active:
            return Response({"detail": "فروشگاه هنوز توسط مدیریت فعال نشده است."}, status=403)
        if not product.title.strip() or not product.description.strip() or not product.category.strip() or product.price_amount <= 0:
            return Response({"detail": "عنوان، توضیحات، دسته‌بندی و قیمت معتبر الزامی است."}, status=400)
        product.status = Product.Status.ACTIVE
        product.save(update_fields=["status", "updated_at"])
        return Response(ProductSerializer(product).data)

class OrderCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        items = request.data.get("items")
        required = ("shipping_name", "shipping_phone", "shipping_address")
        if not isinstance(items, list) or not items or len(items) > 30:
            raise ValidationError({"items": "سبد خرید باید حداقل یک و حداکثر ۳۰ قلم داشته باشد."})
        if any(not request.data.get(k) for k in required):
            raise ValidationError("اطلاعات گیرنده و نشانی ارسال الزامی است.")
        with transaction.atomic():
            product_ids = [x.get("product_id") for x in items if isinstance(x, dict)]
            products = {str(p.public_id): p for p in Product.objects.select_for_update().filter(
                public_id__in=product_ids, status=Product.Status.ACTIVE, seller__is_active=True
            )}
            if len(products) != len(set(product_ids)):
                raise ValidationError("یک یا چند محصول موجود یا فعال نیست.")
            order = Order.objects.create(
                buyer=request.user, shipping_name=request.data["shipping_name"],
                shipping_phone=request.data["shipping_phone"], shipping_address=request.data["shipping_address"],
                shipping_postal_code=request.data.get("shipping_postal_code", "")
            )
            total = 0
            for row in items:
                if not isinstance(row, dict): raise ValidationError("قلم سبد نامعتبر است.")
                product = products.get(str(row.get("product_id")))
                try: qty = int(row.get("quantity", 0))
                except (TypeError, ValueError): raise ValidationError("تعداد نامعتبر است.")
                if not product or qty < 1 or qty > 100 or product.stock_quantity < qty:
                    raise ValidationError("موجودی یا تعداد محصول کافی نیست.")
                line = product.price_amount * qty
                OrderItem.objects.create(order=order, product=product, seller=product.seller,
                    product_title=product.title, unit_price=product.price_amount, quantity=qty, line_total=line)
                product.stock_quantity -= qty
                product.save(update_fields=["stock_quantity", "updated_at"])
                total += line
            order.total_amount = total
            order.save(update_fields=["total_amount", "updated_at"])
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

class MyOrdersView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Order.objects.filter(buyer=self.request.user).prefetch_related("items").order_by("-created_at")

class SellerOrdersView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Order.objects.filter(items__seller__user=self.request.user).distinct().prefetch_related("items").order_by("-created_at")
