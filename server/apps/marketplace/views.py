from django.db import transaction
from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import SellerProfile, Product, Order, OrderItem
from .serializers import SellerProfileSerializer, ProductSerializer, OrderSerializer, SellerOrderSerializer, PaymentTransactionSerializer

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
            currencies = {product.currency for product in products.values()}
            if len(currencies) != 1:
                raise ValidationError({"items": "همه محصولات یک سفارش باید واحد پول یکسان داشته باشند."})
            order_currency = next(iter(currencies))
            order = Order.objects.create(
                buyer=request.user, shipping_name=request.data["shipping_name"],
                shipping_phone=request.data["shipping_phone"], shipping_address=request.data["shipping_address"],
                shipping_postal_code=request.data.get("shipping_postal_code", ""), currency=order_currency,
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
            from apps.commercial.services import calculate_commission, validate_and_reserve_discount
            redemption, discount_amount, final_amount = validate_and_reserve_discount(
                request.data.get("discount_code"), request.user, "marketplace", total,
                order.currency, "marketplace_order", order.public_id
            )
            from decimal import Decimal, ROUND_HALF_UP
            commission_amount = 0
            remaining_discount = discount_amount
            order_items = list(order.items.select_related("product").all())
            for index, order_item in enumerate(order_items):
                if index == len(order_items) - 1:
                    item_discount = remaining_discount
                else:
                    item_discount = int((Decimal(discount_amount) * Decimal(order_item.line_total) / Decimal(total)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if total else 0
                    item_discount = min(item_discount, remaining_discount)
                remaining_discount -= item_discount
                net_line_amount = order_item.line_total - item_discount
                _, item_rate, item_commission = calculate_commission(
                    net_line_amount, scope="marketplace", category=order_item.product.category.strip().lower()
                )
                order_item.discount_amount = item_discount
                order_item.commission_rate = item_rate
                order_item.commission_amount = item_commission
                order_item.save(update_fields=["discount_amount", "commission_rate", "commission_amount"])
                commission_amount += item_commission
            effective_rate = (Decimal(commission_amount) * Decimal("100") / Decimal(final_amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if final_amount else Decimal("0.00")
            order.subtotal_amount = total
            order.discount_amount = discount_amount
            order.total_amount = final_amount
            order.commission_rate = effective_rate
            order.commission_amount = commission_amount
            order.discount_code = redemption.discount_code if redemption else None
            if final_amount == 0:
                order.status = Order.Status.PAID
                if redemption:
                    redemption.status = "consumed"
                    redemption.save(update_fields=["status"])
            order.save(update_fields=[
                "subtotal_amount", "discount_amount", "total_amount", "commission_rate",
                "commission_amount", "discount_code", "status", "updated_at"
            ])
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

class MyOrdersView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Order.objects.filter(buyer=self.request.user).prefetch_related("items").order_by("-created_at")

class SellerOrdersView(generics.ListAPIView):
    # هر فروشنده فقط اقلام متعلق به فروشگاه خودش را در سفارش مشترک می‌بیند.
    serializer_class = SellerOrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Order.objects.filter(items__seller__user=self.request.user).distinct().prefetch_related("items").order_by("-created_at")

class OrderPaymentIntentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        from .models import PaymentTransaction
        key = str(request.data.get("idempotency_key", "")).strip()
        if not key or len(key) > 100:
            raise ValidationError({"idempotency_key": "شناسه یکتای درخواست با حداکثر ۱۰۰ نویسه لازم است."})
        try:
            order = Order.objects.select_for_update().get(public_id=public_id, buyer=request.user)
        except Order.DoesNotExist:
            raise ValidationError("سفارش پیدا نشد.")
        existing = PaymentTransaction.objects.filter(idempotency_key=key).first()
        if existing:
            if existing.buyer_id != request.user.id or existing.order_id != order.id:
                raise ValidationError("این شناسه درخواست قبلاً برای سفارش دیگری استفاده شده است.")
            return Response({"payment": PaymentTransactionSerializer(existing).data})
        if order.status != Order.Status.PENDING or order.total_amount < 1 or order.currency != "IRR":
            raise ValidationError("سفارش برای ایجاد تلاش پرداخت معتبر نیست.")
        payment = PaymentTransaction.objects.create(order=order, buyer=request.user,
            amount=order.total_amount, currency=order.currency, provider="unconfigured",
            status=PaymentTransaction.Status.CREATED, idempotency_key=key)
        return Response({"payment": PaymentTransactionSerializer(payment).data,
            "message": "درگاه هنوز پیکربندی نشده و هیچ مبلغی دریافت نشده است."}, status=201)


class MyPaymentTransactionsView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PaymentTransactionSerializer
    def get_queryset(self):
        from .models import PaymentTransaction
        return PaymentTransaction.objects.filter(buyer=self.request.user).select_related("order")


class OrderCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        from .models import PaymentTransaction
        try:
            order = Order.objects.select_for_update().get(
                public_id=public_id, buyer=request.user
            )
        except Order.DoesNotExist:
            raise ValidationError("سفارش پیدا نشد.")

        if order.status != Order.Status.PENDING:
            raise ValidationError("فقط سفارش در انتظار پرداخت قابل لغو است.")

        payments = PaymentTransaction.objects.select_for_update().filter(order=order)
        if payments.filter(status__in=[
            PaymentTransaction.Status.PENDING,
            PaymentTransaction.Status.SUCCEEDED,
        ]).exists():
            raise ValidationError("وضعیت پرداخت اجازه لغو خودکار سفارش را نمی‌دهد.")

        order_items = list(order.items.select_related("product").order_by("product_id"))
        product_ids = [item.product_id for item in order_items]
        locked_products = {
            product.pk: product
            for product in Product.objects.select_for_update().filter(
                pk__in=product_ids
            ).order_by("pk")
        }
        for item in order_items:
            product = locked_products.get(item.product_id)
            if product is not None:
                product.stock_quantity += item.quantity
                product.save(update_fields=["stock_quantity", "updated_at"])

        payments.filter(status=PaymentTransaction.Status.CREATED).update(
            status=PaymentTransaction.Status.EXPIRED
        )
        from apps.commercial.models import DiscountRedemption
        DiscountRedemption.objects.select_for_update().filter(
            target_type="marketplace_order", target_reference=str(order.public_id),
            status=DiscountRedemption.Status.RESERVED,
        ).update(status=DiscountRedemption.Status.RELEASED)
        order.status = Order.Status.CANCELLED
        order.save(update_fields=["status", "updated_at"])
        return Response({
            "detail": "سفارش لغو شد و موجودی اقلام به فروشگاه‌ها بازگشت.",
            "status": order.status,
        })
