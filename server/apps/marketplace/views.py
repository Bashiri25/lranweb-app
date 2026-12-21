import uuid
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import F
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from .models import SellerProfile, Product, ProductVariant, InventoryMovement, ShoppingCart, CartItem, Order, OrderItem, StoreDiscountCode, StoreDiscountRedemption
from .services import release_unpaid_order, resolve_commission_rule, record_verified_payment, fail_unpaid_payment_and_release
from .gateway import ZarinpalGateway, GatewayError
from .models import PlatformChangeRequest, PlatformCommissionRule, PlatformSubscriptionPlan, PlatformAdminAccount, PlatformAdminGrant
from .platform_controls import (submit_platform_change, decide_platform_change, cancel_platform_change,
    has_platform_permission, grant_platform_admin_permission, revoke_platform_admin_permission)
from .permissions import PlatformAdminMFA
from .models import StoreMembership
from .store_access import store_has_permission
from .serializers import SellerProfileSerializer, ProductSerializer, OrderSerializer, SellerOrderSerializer, PaymentTransactionSerializer, StoreDiscountCodeSerializer, PublicStoreSerializer

class MySellerProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = SellerProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_object(self):
        profile = SellerProfile.objects.filter(user=self.request.user).order_by("id").first()
        if profile is None:
            profile = SellerProfile.objects.create(
                user=self.request.user,
                store_name=self.request.user.display_name or self.request.user.username,
            )
        return profile


class MySellerStoresView(generics.ListCreateAPIView):
    serializer_class = SellerProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SellerProfile.objects.filter(Q(user=self.request.user) | Q(memberships__user=self.request.user, memberships__is_active=True)).distinct().order_by("id")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class MySellerStoreDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = SellerProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SellerProfile.objects.filter(
            Q(user=self.request.user) | Q(memberships__user=self.request.user, memberships__is_active=True)
        ).distinct()

    def get_object(self):
        store = super().get_object()
        required = "view_store" if self.request.method in permissions.SAFE_METHODS else "manage_store_profile"
        if not store_has_permission(self.request.user, store, required):
            raise PermissionDenied("برای مشاهده یا ویرایش این فروشگاه مجوز لازم را نداری.")
        return store


class PublicStoreDetailView(generics.RetrieveAPIView):
    serializer_class = PublicStoreSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"

    def get_queryset(self):
        return SellerProfile.objects.filter(is_active=True)

class ProductListCreateView(generics.ListCreateAPIView):
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    def get_queryset(self):
        qs = Product.objects.select_related("seller", "seller__user").filter(
            (Q(status=Product.Status.ACTIVE, seller__is_active=True, stock_quantity__gt=0, variants__isnull=True) | Q(status=Product.Status.ACTIVE, seller__is_active=True, variants__is_active=True, variants__stock_quantity__gt=0))
        )
        if self.request.user.is_authenticated:
            member_ids = [
                membership.seller_id for membership in StoreMembership.objects.filter(
                    user=self.request.user, is_active=True
                ) if {"view_products", "manage_products", "manage_inventory"} & set(membership.permissions)
            ]
            qs = Product.objects.select_related("seller", "seller__user").filter(
                (Q(status=Product.Status.ACTIVE, seller__is_active=True, stock_quantity__gt=0, variants__isnull=True)
                   | Q(status=Product.Status.ACTIVE, seller__is_active=True, variants__is_active=True, variants__stock_quantity__gt=0))
                | Q(seller__user=self.request.user)
                | Q(seller_id__in=member_ids)
            )
        category, q = self.request.query_params.get("category"), self.request.query_params.get("q")
        if category: qs = qs.filter(category__iexact=category)
        if q: qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        return qs.distinct()

    def create(self, request, *args, **kwargs):
        raw_store_id = request.data.get("target_store_id")
        if raw_store_id not in (None, ""):
            try:
                store_id = int(raw_store_id)
            except (TypeError, ValueError):
                store_id = None
            if store_id is not None:
                store = SellerProfile.objects.filter(pk=store_id).first()
                if store is None or not store_has_permission(
                    request.user, store, "manage_products"
                ):
                    raise PermissionDenied(
                        "برای ثبت محصول در این فروشگاه مجوز مدیریت محصولات لازم است."
                    )
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        store_id = serializer.validated_data.pop("target_store_id", None)
        owned_stores = SellerProfile.objects.filter(user=self.request.user).order_by("id")
        if store_id is not None:
            seller = SellerProfile.objects.filter(pk=store_id).first()
            if seller is None or not store_has_permission(self.request.user, seller, "manage_products"):
                raise PermissionDenied("برای ثبت محصول در این فروشگاه مجوز مدیریت محصولات لازم است.")
        else:
            if owned_stores.count() > 1:
                raise ValidationError({"target_store_id": "برای ساخت محصول، فروشگاه موردنظر را مشخص کنید."})
            seller = owned_stores.first()
            if seller is None:
                seller = SellerProfile.objects.create(
                    user=self.request.user,
                    store_name=self.request.user.display_name or self.request.user.username,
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
        if self.request.method in permissions.SAFE_METHODS:
            if obj.seller.user_id == self.request.user.id:
                return obj
            if obj.status == Product.Status.ACTIVE and obj.seller.is_active:
                return obj
            if not (store_has_permission(self.request.user, obj.seller, "view_products")
                    or store_has_permission(self.request.user, obj.seller, "manage_products")
                    or store_has_permission(self.request.user, obj.seller, "manage_inventory")):
                raise PermissionDenied("به این محصول دسترسی نداری.")
            return obj
        required = "manage_inventory" if "stock_quantity" in self.request.data else "manage_products"
        if not store_has_permission(self.request.user, obj.seller, required):
            raise PermissionDenied("برای این عملیات مجوز فروشگاهی لازم را نداری.")
        return obj

class ProductPublishView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try: product = Product.objects.select_related("seller").get(public_id=public_id)
        except Product.DoesNotExist: return Response({"detail": "محصول پیدا نشد."}, status=404)
        if not store_has_permission(request.user, product.seller, "manage_products"):
            raise PermissionDenied("برای انتشار این محصول مجوز مدیریت محصولات لازم است.")
        seller = product.seller
        if not seller.is_active:
            return Response({"detail": "فروشگاه هنوز توسط مدیریت فعال نشده است."}, status=403)
        if not product.title.strip() or not product.description.strip() or not product.category.strip() or product.price_amount <= 0:
            return Response({"detail": "عنوان، توضیحات، دسته‌بندی و قیمت معتبر الزامی است."}, status=400)
        product.status = Product.Status.ACTIVE
        product.save(update_fields=["status", "updated_at"])
        return Response(ProductSerializer(product).data)


class StoreDiscountCodeListCreateView(generics.ListCreateAPIView):
    serializer_class = StoreDiscountCodeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return StoreDiscountCode.objects.filter(
            seller__user=self.request.user, issuer=StoreDiscountCode.Issuer.SELLER,
            deleted_at__isnull=True
        ).select_related("seller").prefetch_related("products").order_by("-created_at")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        products = serializer.validated_data.get("products", [])
        store_id = serializer.validated_data.pop("target_store_id", None)
        stores = SellerProfile.objects.filter(user=request.user, is_active=True).order_by("id")
        if store_id is not None:
            seller = stores.filter(pk=store_id).first()
            if seller is None:
                raise PermissionDenied("فروشگاه فعال متعلق به حساب شما پیدا نشد.")
        else:
            count = stores.count()
            if count > 1:
                raise ValidationError({"target_store_id": "برای ساخت کد تخفیف، فروشگاه موردنظر را مشخص کنید."})
            seller = stores.first()
            if seller is None:
                raise PermissionDenied("برای ساخت کد تخفیف، فروشگاه فعال لازم است.")
        if any(product.seller_id != seller.id for product in products):
            raise PermissionDenied("فقط محصولات همین فروشگاه را می‌توان به کد تخفیف متصل کرد.")
        serializer.save(seller=seller, issuer=StoreDiscountCode.Issuer.SELLER)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class StoreDiscountCodeDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = StoreDiscountCodeSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "pk"

    def get_queryset(self):
        return StoreDiscountCode.objects.filter(
            seller__user=self.request.user, issuer=StoreDiscountCode.Issuer.SELLER,
            deleted_at__isnull=True
        ).select_related("seller").prefetch_related("products")

    def perform_update(self, serializer):
        target_store_id = serializer.validated_data.pop("target_store_id", None)
        if target_store_id is not None and target_store_id != serializer.instance.seller_id:
            raise ValidationError({"target_store_id": "کد تخفیف پس از ایجاد قابل انتقال به فروشگاه دیگر نیست."})
        products = serializer.validated_data.get("products")
        if products is not None and any(product.seller_id != serializer.instance.seller_id for product in products):
            raise PermissionDenied("فقط محصولات متعلق به همین فروشگاه را می‌توان به کد تخفیف متصل کرد.")
        serializer.save()

    def perform_destroy(self, instance):
        # حذف نرم؛ سوابق مالی و استفاده‌های قبلی حفظ می‌شوند.
        instance.is_active = False
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["is_active", "deleted_at"])


class OrderCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        items = request.data.get("items")
        use_cart = request.data.get("use_cart") is True
        required = ("shipping_name", "shipping_phone", "shipping_address")
        if not use_cart and (not isinstance(items, list) or not items or len(items) > 30):
            raise ValidationError({"items": "سبد خرید باید حداقل یک و حداکثر ۳۰ قلم داشته باشد."})
        if use_cart and items not in (None, []):
            raise ValidationError({"items": "هنگام ثبت سفارش از سبد، فهرست دستی اقلام را هم‌زمان ارسال نکن."})
        if any(not request.data.get(k) for k in required):
            raise ValidationError("اطلاعات گیرنده و نشانی ارسال الزامی است.")
        cart = None
        cart_item_ids = []
        with transaction.atomic():
            if use_cart:
                cart, _ = ShoppingCart.objects.get_or_create(user=request.user)
                cart = ShoppingCart.objects.select_for_update().get(pk=cart.pk)
                cart_rows = list(
                    CartItem.objects.select_for_update(of=("self",)).filter(cart=cart)
                    .select_related("product", "variant").order_by("pk")
                )
                if not cart_rows or len(cart_rows) > 30:
                    raise ValidationError({"items": "سبد خرید باید حداقل یک و حداکثر ۳۰ قلم داشته باشد."})
                items = [{
                    "product_id": str(row.product.public_id),
                    "variant_id": str(row.variant.public_id) if row.variant_id else None,
                    "quantity": row.quantity,
                } for row in cart_rows]
                cart_item_ids = [row.pk for row in cart_rows]
            if any(not isinstance(row, dict) for row in items):
                raise ValidationError({"items": "هر قلم سفارش باید یک شیء معتبر باشد."})
            try:
                product_ids = [str(uuid.UUID(str(row.get("product_id", "")))) for row in items]
                variant_ids = [
                    str(uuid.UUID(str(row["variant_id"])))
                    for row in items if row.get("variant_id")
                ]
            except (ValueError, TypeError, AttributeError):
                raise ValidationError({"items": "شناسه محصول یا تنوع معتبر نیست."})
            products = {
                str(product.public_id): product
                for product in Product.objects.select_for_update().filter(
                    public_id__in=product_ids, status=Product.Status.ACTIVE,
                    seller__is_active=True,
                ).order_by("pk")
            }
            if len(products) != len(set(product_ids)):
                raise ValidationError("یک یا چند محصول موجود یا فعال نیست.")
            variants = {
                str(variant.public_id): variant
                for variant in ProductVariant.objects.select_for_update().filter(
                    public_id__in=variant_ids, is_active=True,
                    product__status=Product.Status.ACTIVE,
                    product__seller__is_active=True,
                ).order_by("pk")
            }
            if len(variants) != len(set(variant_ids)):
                raise ValidationError({"items": "یک یا چند تنوع نامعتبر یا غیرفعال است."})
            raw_codes = request.data.get("discount_codes")
            if raw_codes is None:
                single_code = str(request.data.get("discount_code", "")).strip()
                raw_codes = [single_code] if single_code else []
            if not isinstance(raw_codes, list) or len(raw_codes) > 20:
                raise ValidationError({"discount_codes": "حداکثر ۲۰ کد تخفیف قابل بررسی است."})
            normalized_codes = [str(code).strip().upper() for code in raw_codes if str(code).strip()]
            now = timezone.now()
            # Expire matching names immediately as well as through the scheduled cleanup.
            StoreDiscountCode.objects.filter(
                code__in=normalized_codes, is_active=True, is_exhausted=False,
                deleted_at__isnull=True, ends_at__lte=now,
            ).update(is_active=False)
            if len(normalized_codes) != len(set(normalized_codes)):
                raise ValidationError({"discount_codes": "یک کد را نمی‌توان چند بار وارد کرد."})
            discounts = list(StoreDiscountCode.objects.select_for_update(of=("self",)).filter(
                code__in=normalized_codes, is_active=True, is_exhausted=False, deleted_at__isnull=True
            ).select_related("seller").order_by("pk"))
            if len(discounts) != len(normalized_codes):
                raise ValidationError({"discount_codes": "یک یا چند کد تخفیف نامعتبر یا غیرفعال است."})
            seen_discount_scopes = set()
            for discount in discounts:
                if discount.issuer == StoreDiscountCode.Issuer.SELLER:
                    if not discount.seller_id or not discount.seller.is_active:
                        raise ValidationError({"discount_codes": f"فروشگاه صادرکننده کد {discount.code} فعال نیست."})
                    scope = ("seller", discount.seller_id)
                else:
                    scope = ("platform", 0)
                if now < discount.starts_at or now >= discount.ends_at:
                    raise ValidationError({"discount_codes": f"کد {discount.code} در حال حاضر قابل استفاده نیست."})
                if scope in seen_discount_scopes:
                    raise ValidationError({"discount_codes": "برای هر فروشگاه فقط یک کد و برای کل سفارش فقط یک کد پلتفرم قابل استفاده است."})
                seen_discount_scopes.add(scope)
                if discount.usage_limit is not None and discount.usage_count >= discount.usage_limit:
                    raise ValidationError({"discount_codes": f"ظرفیت کد {discount.code} تکمیل شده است."})
                used_by_user = StoreDiscountRedemption.objects.filter(
                    discount_code=discount, user=request.user, is_released=False
                ).count()
                if used_by_user >= discount.per_user_limit:
                    raise ValidationError({"discount_codes": f"سهمیه استفاده از کد {discount.code} تمام شده است."})

            order = Order.objects.create(
                buyer=request.user, shipping_name=request.data["shipping_name"],
                shipping_phone=request.data["shipping_phone"], shipping_address=request.data["shipping_address"],
                shipping_postal_code=request.data.get("shipping_postal_code", "")
            )
            total = 0
            eligible_totals = {}
            eligible_by_item = {}
            item_seller_ids = {}
            for row in items:
                if not isinstance(row, dict): raise ValidationError("قلم سبد نامعتبر است.")
                product = products.get(str(row.get("product_id")))
                variant_id = str(row.get("variant_id", "")).strip()
                variant = variants.get(variant_id) if variant_id else None
                if variant_id and variant is None:
                    raise ValidationError({"items": "تنوع انتخاب‌شده معتبر یا فعال نیست."})
                try: qty = int(row.get("quantity", 0))
                except (TypeError, ValueError): raise ValidationError("تعداد نامعتبر است.")
                if not product or qty < 1 or qty > 100:
                    raise ValidationError("محصول یا تعداد سفارش معتبر نیست.")
                has_variants = product.variants.exists()
                if has_variants and variant is None:
                    raise ValidationError({"items": f"برای محصول «{product.title}» باید یک تنوع انتخاب کنی."})
                if variant is not None and variant.product_id != product.pk:
                    raise ValidationError({"items": "تنوع انتخاب‌شده متعلق به این محصول نیست."})
                stock_target = variant if variant is not None else product
                if stock_target.stock_quantity < qty:
                    raise ValidationError({"items": f"موجودی تنوع یا محصول «{product.title}» کافی نیست."})
                unit_price = variant.price_amount if variant is not None and variant.price_amount is not None else product.price_amount
                line = unit_price * qty
                commission_rule = resolve_commission_rule(
                    seller_id=product.seller_id, category=product.category, at=now
                )
                commission_basis = commission_rule.commission_basis if commission_rule else None
                commission_status = (
                    "awaiting_rule" if commission_rule is None
                    else ("awaiting_basis" if commission_basis is None else "awaiting_capture")
                )
                order_item = OrderItem.objects.create(
                    order=order, product=product, variant=variant, seller=product.seller,
                    product_title=product.title,
                    variant_title=variant.title if variant else "",
                    unit_price=unit_price, quantity=qty, line_total=line,
                    commission_rate_bps=commission_rule.rate_bps if commission_rule else None,
                    commission_rule_version=commission_rule.version if commission_rule else None,
                    commission_basis=commission_basis,
                    commission_status=commission_status,
                )
                item_seller_ids[order_item.pk] = product.seller_id
                stock_before = stock_target.stock_quantity
                stock_target.stock_quantity -= qty
                stock_target.save(update_fields=["stock_quantity", "updated_at"])
                InventoryMovement.objects.create(
                    seller=product.seller, product=product, variant=variant,
                    order_item=order_item, actor=request.user,
                    quantity_delta=-qty, quantity_before=stock_before,
                    quantity_after=stock_target.stock_quantity,
                    reason=InventoryMovement.Reason.ORDER_RESERVED,
                    note=f"رزرو سفارش {order.public_id}",
                    idempotency_key=f"order:{order.public_id}:item:{order_item.pk}:reserve",
                )
                total += line
                for discount in discounts:
                    seller_matches = (
                        discount.issuer == StoreDiscountCode.Issuer.PLATFORM
                        or product.seller_id == discount.seller_id
                    )
                    product_matches = (
                        discount.applies_to_all_products
                        or discount.products.filter(pk=product.pk).exists()
                    )
                    if seller_matches and product_matches:
                        eligible_totals[discount.pk] = eligible_totals.get(discount.pk, 0) + line
                        by_item = eligible_by_item.setdefault(discount.pk, {})
                        by_item[order_item.pk] = line

            total_discount = 0
            for discount in discounts:
                eligible_total = eligible_totals.get(discount.pk, 0)
                if eligible_total == 0:
                    raise ValidationError({"discount_codes": f"کد {discount.code} شامل هیچ‌یک از محصولات این سفارش نیست."})
                if eligible_total < discount.minimum_order_amount:
                    raise ValidationError({"discount_codes": f"حداقل مبلغ خرید برای کد {discount.code} تأمین نشده است."})
                if discount.discount_type == StoreDiscountCode.DiscountType.PERCENT:
                    discount_amount = (eligible_total * discount.value) // 100
                else:
                    discount_amount = min(eligible_total, discount.value)
                if discount.max_discount_amount is not None:
                    discount_amount = min(discount_amount, discount.max_discount_amount)
                if discount_amount <= 0:
                    raise ValidationError({"discount_codes": f"مبلغ تخفیف کد {discount.code} معتبر نیست."})
                total_discount += discount_amount
                item_weights = eligible_by_item.get(discount.pk, {})
                item_allocations = {}
                allocated = 0
                for item_id, weight in sorted(item_weights.items()):
                    part = (discount_amount * weight) // eligible_total
                    item_allocations[str(item_id)] = part
                    allocated += part
                remainder = discount_amount - allocated
                for item_id in sorted(item_weights)[:remainder]:
                    item_allocations[str(item_id)] += 1

                seller_allocations = {}
                for item_key, amount in item_allocations.items():
                    seller_id = item_seller_ids[int(item_key)]
                    seller_key = str(seller_id)
                    seller_allocations[seller_key] = seller_allocations.get(seller_key, 0) + amount

                discount.usage_count += 1
                update_fields = ["usage_count"]
                if discount.usage_limit is not None and discount.usage_count >= discount.usage_limit:
                    discount.is_exhausted = True
                    discount.is_active = False
                    update_fields.extend(["is_exhausted", "is_active"])
                discount.save(update_fields=update_fields)
                StoreDiscountRedemption.objects.create(
                    discount_code=discount, user=request.user, order=order,
                    discount_amount=discount_amount, seller_allocations=seller_allocations,
                    item_allocations=item_allocations,
                )

            order.subtotal_amount = total
            order.discount_amount = total_discount
            order.discount_code = discounts[0] if discounts else None
            order.total_amount = total - total_discount
            order.save(update_fields=["subtotal_amount", "discount_amount", "discount_code", "total_amount", "updated_at"])
            if cart is not None and cart_item_ids:
                CartItem.objects.filter(cart=cart, pk__in=cart_item_ids).delete()
                cart.save(update_fields=["updated_at"])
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
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment_intent"

    def post(self, request, public_id):
        from .models import PaymentTransaction
        key = str(request.data.get("idempotency_key", "")).strip()
        if not key or len(key) > 100:
            raise ValidationError({"idempotency_key": "شناسه یکتای درخواست با حداکثر ۱۰۰ نویسه لازم است."})

        gateway = ZarinpalGateway()
        with transaction.atomic():
            try:
                order = Order.objects.select_for_update().get(
                    public_id=public_id, buyer=request.user
                )
            except Order.DoesNotExist:
                raise ValidationError("سفارش پیدا نشد.")

            existing = PaymentTransaction.objects.filter(idempotency_key=key).first()
            if existing:
                if existing.buyer_id != request.user.id or existing.order_id != order.id:
                    raise ValidationError("این شناسه درخواست قبلاً برای سفارش دیگری استفاده شده است.")
                payload = {"payment": PaymentTransactionSerializer(existing).data}
                if existing.provider_authority:
                    payload["payment_url"] = self._payment_url(existing.provider_authority, gateway.sandbox)
                return Response(payload)

            active = PaymentTransaction.objects.filter(
                order=order,
                status__in=[PaymentTransaction.Status.CREATED, PaymentTransaction.Status.PENDING],
            ).order_by("-created_at").first()
            if active:
                payload = {"payment": PaymentTransactionSerializer(active).data}
                if active.provider_authority:
                    payload["payment_url"] = self._payment_url(active.provider_authority, gateway.sandbox)
                if active.status == PaymentTransaction.Status.CREATED:
                    payload["detail"] = "درخواست پرداخت قبلی هنوز در حال آماده‌سازی است؛ چند لحظه دیگر وضعیت را بررسی کن."
                    return Response(payload, status=status.HTTP_409_CONFLICT)
                payload["detail"] = "برای این سفارش یک پرداخت در انتظار نتیجه وجود دارد."
                return Response(payload, status=status.HTTP_200_OK)

            if order.status != Order.Status.PENDING or order.total_amount < 1 or order.currency != "IRR":
                raise ValidationError("سفارش برای ایجاد تلاش پرداخت معتبر نیست.")
            if order.items.filter(
                commission_rate_bps__isnull=True
            ).exists() or order.items.filter(commission_basis__isnull=True).exists():
                raise ValidationError("تا تعیین نرخ و مبنای پورسانت توسط مدیریت کل، پرداخت این سفارش فعال نمی‌شود.")
            if order.payment_expires_at <= timezone.now() + timedelta(seconds=30):
                raise ValidationError("مهلت پرداخت سفارش کافی نیست؛ سفارش را دوباره ثبت کن.")
            provider = ZarinpalGateway.PROVIDER if gateway.configured else "unconfigured"
            payment = PaymentTransaction.objects.create(
                order=order, buyer=request.user, amount=order.total_amount,
                currency=order.currency, provider=provider,
                status=PaymentTransaction.Status.CREATED, idempotency_key=key,
            )

        if not gateway.configured:
            return Response({
                "payment": PaymentTransactionSerializer(payment).data,
                "message": "درگاه پیکربندی نشده است؛ هیچ مبلغی دریافت نشده است.",
            }, status=status.HTTP_201_CREATED)

        try:
            gateway_result = gateway.create_payment(
                amount=payment.amount,
                description=f"پرداخت سفارش {order.public_id}",
                order_public_id=order.public_id,
            )
        except GatewayError as exc:
            PaymentTransaction.objects.filter(
                pk=payment.pk, status=PaymentTransaction.Status.CREATED
            ).update(
                status=PaymentTransaction.Status.FAILED,
                failure_reason=str(exc)[:300],
            )
            release_unpaid_order(order.pk, allow_before_deadline=True)
            return Response(
                {"detail": str(exc), "payment": PaymentTransactionSerializer(
                    PaymentTransaction.objects.get(pk=payment.pk)
                ).data},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        with transaction.atomic():
            locked_order = Order.objects.select_for_update().get(pk=order.pk)
            locked_payment = PaymentTransaction.objects.select_for_update().get(pk=payment.pk)
            if (
                locked_order.status != Order.Status.PENDING
                or locked_order.payment_expires_at <= timezone.now()
                or locked_payment.status != PaymentTransaction.Status.CREATED
            ):
                locked_payment.status = PaymentTransaction.Status.EXPIRED
                locked_payment.provider_authority = gateway_result["authority"]
                locked_payment.failure_reason = "Order expired while payment request was being initialized."
                locked_payment.save(update_fields=[
                    "status", "provider_authority", "failure_reason", "updated_at"
                ])
                return Response(
                    {"detail": "مهلت سفارش هنگام ایجاد پرداخت پایان یافت؛ پرداخت را ادامه نده."},
                    status=status.HTTP_409_CONFLICT,
                )
            locked_payment.provider_authority = gateway_result["authority"]
            locked_payment.status = PaymentTransaction.Status.PENDING
            locked_payment.save(update_fields=["provider_authority", "status", "updated_at"])

        return Response({
            "payment": PaymentTransactionSerializer(locked_payment).data,
            "payment_url": gateway_result["payment_url"],
        }, status=status.HTTP_201_CREATED)

    @staticmethod
    def _payment_url(authority, sandbox):
        host = "https://sandbox.zarinpal.com" if sandbox else "https://www.zarinpal.com"
        return f"{host}/pg/StartPay/{authority}"


class ZarinpalCallbackView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment_callback"

    def get(self, request):
        from .models import PaymentTransaction
        authority = str(request.query_params.get("Authority", "")).strip()
        if not authority or len(authority) > 160:
            raise ValidationError({"detail": "شناسه بازگشت پرداخت معتبر نیست."})
        try:
            payment = PaymentTransaction.objects.select_related("order").get(
                provider=ZarinpalGateway.PROVIDER,
                provider_authority=authority,
            )
        except PaymentTransaction.DoesNotExist:
            raise ValidationError({"detail": "پرداخت متناظر پیدا نشد."})

        if payment.status == PaymentTransaction.Status.SUCCEEDED:
            return Response({
                "status": "succeeded",
                "order_public_id": str(payment.order.public_id),
                "detail": "این پرداخت قبلاً تأیید شده است.",
            })
        if payment.status != PaymentTransaction.Status.PENDING:
            return Response({"status": payment.status, "detail": "این تلاش پرداخت دیگر فعال نیست."},
                            status=status.HTTP_409_CONFLICT)
        # Never trust the browser's Status parameter. Verify the authority with
        # the provider for both OK and NOK callbacks before changing order state.
        gateway = ZarinpalGateway()
        try:
            verification = gateway.verify_payment(
                authority=authority, amount=payment.amount
            )
        except GatewayError as exc:
            return Response(
                {"status": "pending", "detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if not verification["verified"]:
            fail_unpaid_payment_and_release(
                payment.pk,
                reason=f"Zarinpal verification rejected (code {verification['code']}).",
            )
            return Response({
                "status": "failed",
                "detail": "درگاه پرداخت را تأیید نکرد؛ سفارش لغو و موجودی آزاد شد، اگر پرداخت دیگری در انتظار نباشد.",
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            capture = record_verified_payment(
                payment.pk,
                provider=ZarinpalGateway.PROVIDER,
                provider_reference=verification["provider_reference"],
                captured_amount=payment.amount,
                currency=payment.currency,
            )
        except ValueError as exc:
            return Response(
                {"status": "reconciliation_required", "detail": str(exc)},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({
            "status": "succeeded",
            "order_public_id": str(capture.order.public_id),
            "provider_reference": capture.provider_reference,
            "detail": "پرداخت از سمت درگاه تأیید و سفارش ثبت نهایی شد.",
        })


class MyPaymentTransactionsView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PaymentTransactionSerializer
    def get_queryset(self):
        from .models import PaymentTransaction
        return PaymentTransaction.objects.filter(buyer=self.request.user).select_related("order")


class OrderCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        try:
            order = Order.objects.only("pk", "buyer_id").get(
                public_id=public_id, buyer=request.user
            )
        except Order.DoesNotExist:
            raise ValidationError("سفارش پیدا نشد.")

        if not release_unpaid_order(order.pk, allow_before_deadline=True):
            raise ValidationError(
                "سفارش قابل لغو نیست؛ ممکن است مهلت پرداخت تمام نشده باشد یا وضعیت پرداخت نیازمند استعلام از درگاه باشد."
            )
        return Response({
            "detail": "سفارش لغو شد و موجودی و سهمیه تخفیف آن آزاد شد.",
            "status": Order.Status.CANCELLED,
        })


class PlatformChangeRequestListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def get(self, request):
        category_permissions = {
            "commission": ("marketplace.submit_commission_change", "marketplace.approve_commission_change"),
            "subscription": ("marketplace.submit_subscription_change", "marketplace.approve_subscription_change"),
            "platform_discount": ("marketplace.submit_platform_discount_change", "marketplace.approve_platform_discount_change"),
        }
        request_filter = None
        for category, (submit_permission, approve_permission) in category_permissions.items():
            if has_platform_permission(request.user, approve_permission):
                category_filter = Q(category=category)
            elif has_platform_permission(request.user, submit_permission):
                # Submit-only managers can see only their own requests.
                category_filter = Q(category=category, requested_by=request.user)
            else:
                continue
            request_filter = category_filter if request_filter is None else request_filter | category_filter
        queryset = (
            PlatformChangeRequest.objects.filter(request_filter)
            if request_filter is not None else PlatformChangeRequest.objects.none()
        )
        rows = [{
            "id": item.pk, "category": item.category, "action": item.action,
            "payload": item.payload, "status": item.status,
            "requested_by": item.requested_by_id,
            "approved_by": item.approved_by_id,
            "requested_at": item.requested_at,
            "reviewed_at": item.reviewed_at, "applied_at": item.applied_at,
            "decisions": [{
                "actor_id": decision.actor_id, "decision": decision.decision,
                "note": decision.note, "created_at": decision.created_at,
            } for decision in item.decisions.all()],
        } for item in queryset.select_related("requested_by", "approved_by").prefetch_related("decisions")[:200]]
        return Response({"results": rows})

    def post(self, request):
        change = submit_platform_change(
            actor=request.user,
            category=request.data.get("category"),
            action=request.data.get("action"),
            payload=request.data.get("payload"),
        )
        return Response({
            "id": change.pk, "category": change.category,
            "action": change.action, "status": change.status,
            "requested_at": change.requested_at,
        }, status=status.HTTP_201_CREATED)


class PlatformChangeDecisionView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def post(self, request, pk):
        change = decide_platform_change(
            actor=request.user, request_id=pk,
            decision=request.data.get("decision"),
            note=str(request.data.get("note", ""))[:2000],
        )
        return Response({
            "id": change.pk, "status": change.status,
            "approved_by": change.approved_by_id,
            "reviewed_at": change.reviewed_at, "applied_at": change.applied_at,
        })


class PlatformChangeCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def post(self, request, pk):
        change = cancel_platform_change(
            actor=request.user, request_id=pk,
            note=str(request.data.get("note", ""))[:2000],
        )
        return Response({"id": change.pk, "status": change.status})


class PlatformCommercialOverviewView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def get(self, request):
        now = timezone.now()
        result = {}
        if has_platform_permission(request.user, "marketplace.submit_commission_change") or has_platform_permission(request.user, "marketplace.approve_commission_change"):
            result["commission_rules"] = list(
                PlatformCommissionRule.objects.filter(is_active=True)
                .order_by("scope", "category_key", "seller_id", "-version")
                .values("id", "scope", "category_key", "seller_id", "rate_bps",
                        "commission_basis", "version", "effective_from", "effective_until")
            )
        if has_platform_permission(request.user, "marketplace.submit_subscription_change") or has_platform_permission(request.user, "marketplace.approve_subscription_change"):
            result["subscription_plans"] = list(
                PlatformSubscriptionPlan.objects.filter(is_active=True)
                .order_by("code", "-version")
                .values("id", "code", "title", "description", "price_amount",
                        "duration_days", "features", "limits", "version",
                        "effective_from", "effective_until")
            )
        if has_platform_permission(request.user, "marketplace.submit_platform_discount_change") or has_platform_permission(request.user, "marketplace.approve_platform_discount_change"):
            result["platform_discounts"] = list(
                StoreDiscountCode.objects.filter(
                    seller__isnull=True, issuer=StoreDiscountCode.Issuer.PLATFORM,
                    deleted_at__isnull=True
                ).order_by("-created_at")
                .values("id", "code", "discount_type", "value",
                        "max_discount_amount", "minimum_order_amount",
                        "starts_at", "ends_at", "usage_count", "usage_limit",
                        "is_active", "is_exhausted")
            )
        return Response({"as_of": now, **result})


class PlatformAdminGrantListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def _require_primary(self, user):
        if not PlatformAdminAccount.objects.filter(user=user, is_active=True).exists():
            raise PermissionDenied("فقط مدیران اصلی به مدیریت دسترسی‌ها دسترسی دارند.")

    def get(self, request):
        self._require_primary(request.user)
        rows = list(
            PlatformAdminGrant.objects.select_related("user", "granted_by", "revoked_by")
            .order_by("-granted_at")[:500]
            .values("id", "user_id", "user__username", "permission_code",
                    "granted_by_id", "granted_at", "revoked_by_id",
                    "revoked_at", "note")
        )
        return Response({"results": rows})

    def post(self, request):
        self._require_primary(request.user)
        try:
            target = get_user_model().objects.get(pk=request.data.get("user_id"), is_active=True)
        except (get_user_model().DoesNotExist, TypeError, ValueError):
            raise ValidationError({"user_id": "حساب فعال موردنظر پیدا نشد."})
        grant = grant_platform_admin_permission(
            actor=request.user, target=target,
            permission_code=request.data.get("permission_code"),
            note=str(request.data.get("note", ""))[:500],
        )
        return Response({"id": grant.pk, "user_id": grant.user_id,
                         "permission_code": grant.permission_code,
                         "granted_at": grant.granted_at}, status=status.HTTP_201_CREATED)


class PlatformAdminGrantRevokeView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def post(self, request, pk):
        grant = revoke_platform_admin_permission(
            actor=request.user, grant_id=pk,
            note=str(request.data.get("note", ""))[:350],
        )
        return Response({"id": grant.pk, "revoked_at": grant.revoked_at,
                         "revoked_by": grant.revoked_by_id})


class PlatformAdminSelfProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def get(self, request):
        account = PlatformAdminAccount.objects.filter(user=request.user, is_active=True).first()
        grants = list(PlatformAdminGrant.objects.filter(
            user=request.user, revoked_at__isnull=True
        ).values_list("permission_code", flat=True))
        if not account and not grants:
            raise PermissionDenied("این حساب دسترسی مدیریتی پلتفرم ندارد.")
        return Response({
            "user_id": request.user.pk,
            "username": request.user.get_username(),
            "slot": account.slot if account else "delegated",
            "display_name": account.display_name if account else request.user.display_name,
            "is_active": account.is_active if account else True,
            "permissions": ["all"] if account else grants,
        })

    def patch(self, request):
        account = PlatformAdminAccount.objects.filter(user=request.user, is_active=True).first()
        if not account:
            raise PermissionDenied("مدیران واگذارشده اجازه تغییر مشخصات حساب مدیر اصلی را ندارند.")
        if set(request.data.keys()) != {"display_name"}:
            raise ValidationError({"display_name": "فقط نام نمایشی مدیر قابل تغییر است."})
        display_name = request.data.get("display_name")
        if not isinstance(display_name, str) or len(display_name.strip()) > 120:
            raise ValidationError({"display_name": "نام نمایشی باید حداکثر ۱۲۰ نویسه باشد."})
        account.display_name = display_name.strip()
        account.save(update_fields=["display_name", "updated_at"])
        return Response({
            "username": request.user.get_username(),
            "slot": account.slot,
            "display_name": account.display_name,
            "is_active": account.is_active,
        })
