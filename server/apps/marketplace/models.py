import uuid
from datetime import timedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

class SellerProfile(models.Model):
    class SellerType(models.TextChoices):
        INDIVIDUAL = "individual", "شخص حقیقی"
        BUSINESS = "business", "کسب‌وکار"
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="seller_profiles")
    slug = models.SlugField(max_length=180, unique=True, blank=True, allow_unicode=True, db_index=False)
    seller_type = models.CharField(max_length=12, choices=SellerType.choices, default=SellerType.INDIVIDUAL)
    store_name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base = slugify(self.store_name, allow_unicode=True) or "store"
            candidate = base[:150]
            suffix = 1
            while SellerProfile.objects.exclude(pk=self.pk).filter(slug=candidate).exists():
                suffix += 1
                candidate = f"{base[:150]}-{suffix}"
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self): return self.store_name

class Product(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        ACTIVE = "active", "فعال"
        PAUSED = "paused", "متوقف"
        ARCHIVED = "archived", "بایگانی"
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="products")
    title = models.CharField(max_length=180)
    description = models.TextField()
    category = models.CharField(max_length=100, db_index=True)
    sku = models.CharField(max_length=80, blank=True)
    price_amount = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="IRR")
    stock_quantity = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "category", "-created_at"])]
    def __str__(self): return self.title


class ProductVariant(models.Model):
    """A sellable option (for example size/color) with its own independent stock."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="variants")
    title = models.CharField(max_length=120)
    sku = models.CharField(max_length=80, blank=True)
    attributes = models.JSONField(default=dict, blank=True)
    price_amount = models.PositiveBigIntegerField(null=True, blank=True)
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["product", "sku"], condition=~models.Q(sku=""), name="uniq_product_variant_sku"),
            models.CheckConstraint(condition=models.Q(price_amount__isnull=True) | models.Q(price_amount__gt=0), name="variant_price_positive"),
        ]

    def __str__(self):
        return f"{self.product.title} — {self.title}"


class ShoppingCart(models.Model):
    """One persistent, non-reserving cart per account."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="shopping_cart",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class CartItem(models.Model):
    cart = models.ForeignKey(ShoppingCart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="cart_items")
    variant = models.ForeignKey(
        ProductVariant, null=True, blank=True,
        on_delete=models.PROTECT, related_name="cart_items",
    )
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product"],
                condition=models.Q(variant__isnull=True),
                name="uniq_cart_base_product",
            ),
            models.UniqueConstraint(
                fields=["cart", "product", "variant"],
                condition=models.Q(variant__isnull=False),
                name="uniq_cart_product_variant",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="cart_item_quantity_positive",
            ),
        ]


class StoreDiscountCode(models.Model):
    class DiscountType(models.TextChoices):
        PERCENT = "percent", "درصدی"
        FIXED = "fixed", "مبلغ ثابت"

    class Issuer(models.TextChoices):
        SELLER = "seller", "فروشنده"
        PLATFORM = "platform", "پلتفرم"

    seller = models.ForeignKey(SellerProfile, null=True, blank=True, on_delete=models.PROTECT, related_name="discount_codes")
    issuer = models.CharField(max_length=10, choices=Issuer.choices, default=Issuer.SELLER, db_index=True)
    code = models.CharField(max_length=40)
    discount_type = models.CharField(max_length=10, choices=DiscountType.choices)
    value = models.PositiveBigIntegerField()
    max_discount_amount = models.PositiveBigIntegerField(null=True, blank=True)
    minimum_order_amount = models.PositiveBigIntegerField(default=0)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    per_user_limit = models.PositiveIntegerField(default=1)
    usage_count = models.PositiveIntegerField(default=0)
    applies_to_all_products = models.BooleanField(default=True)
    products = models.ManyToManyField(Product, blank=True, related_name="store_discount_codes")
    is_active = models.BooleanField(default=True)
    is_exhausted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["code"], condition=models.Q(is_active=True, is_exhausted=False, deleted_at__isnull=True), name="uniq_active_discount_code"),
            models.CheckConstraint(condition=models.Q(value__gt=0), name="store_discount_value_positive"),
            models.CheckConstraint(condition=models.Q(per_user_limit__gt=0), name="store_discount_per_user_positive"),
            models.CheckConstraint(condition=~models.Q(discount_type="percent") | models.Q(value__lte=100), name="discount_percent_max_100"),
        ]
        indexes = [models.Index(fields=["seller", "is_active", "starts_at", "ends_at"])]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        owner = self.seller.store_name if self.seller_id else "پلتفرم"
        return f"{owner}: {self.code}"


def default_order_payment_expiry():
    return timezone.now() + timedelta(minutes=15)


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار پرداخت"
        PAID = "paid", "پرداخت‌شده"
        PROCESSING = "processing", "در حال آماده‌سازی"
        SHIPPED = "shipped", "ارسال‌شده"
        COMPLETED = "completed", "تکمیل‌شده"
        CANCELLED = "cancelled", "لغوشده"
        REFUNDED = "refunded", "مرجوع‌شده"
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="market_orders")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    payment_expires_at = models.DateTimeField(default=default_order_payment_expiry, db_index=True)
    total_amount = models.PositiveBigIntegerField(default=0)
    subtotal_amount = models.PositiveBigIntegerField(default=0)
    discount_amount = models.PositiveBigIntegerField(default=0)
    discount_code = models.ForeignKey("StoreDiscountCode", null=True, blank=True, on_delete=models.PROTECT, related_name="orders")
    currency = models.CharField(max_length=3, default="IRR")
    shipping_name = models.CharField(max_length=120)
    shipping_phone = models.CharField(max_length=20)
    shipping_address = models.TextField()
    shipping_postal_code = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self): return str(self.public_id)


class StoreDiscountRedemption(models.Model):
    discount_code = models.ForeignKey(StoreDiscountCode, on_delete=models.PROTECT, related_name="redemptions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="store_discount_redemptions")
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="discount_redemptions")
    discount_amount = models.PositiveBigIntegerField()
    is_released = models.BooleanField(default=False)
    seller_allocations = models.JSONField(default=dict, blank=True)
    item_allocations = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["discount_code", "order"], name="uniq_discount_order_redemption"),
        ]
        indexes = [models.Index(fields=["discount_code", "user"])]


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    variant = models.ForeignKey("ProductVariant", null=True, blank=True, on_delete=models.PROTECT, related_name="order_items")
    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="order_items")
    product_title = models.CharField(max_length=180)
    variant_title = models.CharField(max_length=120, blank=True)
    unit_price = models.PositiveBigIntegerField()
    quantity = models.PositiveIntegerField()
    line_total = models.PositiveBigIntegerField()
    commission_rate_bps = models.PositiveIntegerField(null=True, blank=True)
    commission_rule_version = models.PositiveIntegerField(null=True, blank=True)
    commission_basis = models.CharField(max_length=20, null=True, blank=True, choices=[
        ("seller_gross", "مبلغ اصلی فروشنده"),
        ("customer_paid", "مبلغ پرداختی مشتری"),
    ])
    commission_amount = models.PositiveBigIntegerField(null=True, blank=True)
    commission_status = models.CharField(max_length=20, default="awaiting_basis", choices=[
        ("awaiting_rule", "در انتظار نرخ"),
        ("awaiting_basis", "در انتظار تعیین مبنای پورسانت"),
        ("awaiting_capture", "در انتظار تأیید پرداخت"),
        ("calculated", "محاسبه‌شده"),
    ])
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="order_item_quantity_positive")]

class PaymentTransaction(models.Model):
    """ثبت داخلی تلاش پرداخت؛ تا اتصال درگاه، هیچ پرداختی را موفق اعلام نمی‌کند."""
    class Status(models.TextChoices):
        CREATED = "created", "ایجادشده"
        PENDING = "pending", "در انتظار نتیجه درگاه"
        SUCCEEDED = "succeeded", "تأییدشده"
        FAILED = "failed", "ناموفق"
        EXPIRED = "expired", "منقضی‌شده"
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payment_transactions")
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payment_transactions")
    amount = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="IRR")
    provider = models.CharField(max_length=40, default="unconfigured")
    provider_authority = models.CharField(max_length=160, blank=True, db_index=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.CREATED)
    idempotency_key = models.CharField(max_length=100, unique=True)
    provider_reference = models.CharField(max_length=160, blank=True)
    failure_reason = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["order", "status"])]
        constraints = [
            models.UniqueConstraint(
                fields=["order"],
                condition=models.Q(status="pending"),
                name="uniq_pending_payment_per_order",
            ),
            models.UniqueConstraint(
                fields=["provider", "provider_authority"],
                condition=~models.Q(provider_authority=""),
                name="uniq_payment_provider_authority",
            ),
        ]


class PaymentCapture(models.Model):
    """Immutable record of money confirmed by a trusted payment-provider verifier."""
    transaction = models.OneToOneField(
        PaymentTransaction, on_delete=models.PROTECT, related_name="capture"
    )
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payment_captures")
    provider = models.CharField(max_length=40)
    provider_reference = models.CharField(max_length=160)
    amount = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="IRR")
    verified_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk and PaymentCapture.objects.filter(pk=self.pk).exists():
            raise RuntimeError("Payment captures are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Payment captures cannot be deleted.")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_reference"],
                name="uniq_provider_capture_reference",
            ),
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="payment_capture_amount_positive"),
        ]


class SellerPaymentAllocation(models.Model):
    """Allocation of the net captured order amount to each participating store."""
    capture = models.ForeignKey(PaymentCapture, on_delete=models.PROTECT, related_name="seller_allocations")
    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="payment_allocations")
    subtotal_amount = models.PositiveBigIntegerField()
    discount_amount = models.PositiveBigIntegerField(default=0)
    platform_discount_amount = models.PositiveBigIntegerField(default=0)
    seller_payable_amount = models.PositiveBigIntegerField()
    commission_amount = models.PositiveBigIntegerField(default=0)
    seller_receivable_amount = models.PositiveBigIntegerField(default=0)
    commission_status = models.CharField(max_length=16, default="pending", choices=[("pending", "در انتظار محاسبه"), ("calculated", "محاسبه‌شده")])
    net_paid_amount = models.PositiveBigIntegerField()

    def save(self, *args, **kwargs):
        if self.pk and SellerPaymentAllocation.objects.filter(pk=self.pk).exists():
            raise RuntimeError("Seller payment allocations are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Seller payment allocations cannot be deleted.")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["capture", "seller"], name="uniq_capture_seller_allocation"),
            models.CheckConstraint(condition=models.Q(net_paid_amount__gte=0), name="seller_allocation_net_nonnegative"),
        ]


class PlatformCommissionRule(models.Model):
    """Versioned commission configuration; rates are integer basis points."""
    class Scope(models.TextChoices):
        GLOBAL = "global", "کل پلتفرم"
        CATEGORY = "category", "دسته‌بندی"
        SELLER = "seller", "فروشگاه"

    scope = models.CharField(max_length=12, choices=Scope.choices)
    category_key = models.CharField(max_length=120, blank=True)
    seller = models.ForeignKey(SellerProfile, null=True, blank=True, on_delete=models.PROTECT, related_name="commission_rules")
    rate_bps = models.PositiveIntegerField()
    commission_basis = models.CharField(max_length=20, null=True, blank=True, choices=[("seller_gross", "مبلغ اصلی فروشنده"), ("customer_paid", "مبلغ پرداختی مشتری")])
    effective_from = models.DateTimeField(db_index=True)
    effective_until = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(rate_bps__lte=10000), name="commission_rate_at_most_100pct"),
            models.CheckConstraint(condition=models.Q(effective_until__isnull=True) | models.Q(effective_until__gt=models.F("effective_from")), name="commission_rule_valid_period"),
            models.UniqueConstraint(fields=["scope", "category_key", "seller", "version"], name="uniq_commission_rule_version"),
        ]


class PlatformSubscriptionPlan(models.Model):
    """Versioned platform subscription offer. Money uses integer IRR."""
    code = models.SlugField(max_length=60)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    price_amount = models.PositiveBigIntegerField()
    duration_days = models.PositiveIntegerField()
    features = models.JSONField(default=dict, blank=True)
    limits = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=False)
    version = models.PositiveIntegerField(default=1)
    effective_from = models.DateTimeField()
    effective_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["code", "version"], name="uniq_subscription_plan_version"),
            models.CheckConstraint(condition=models.Q(duration_days__gt=0), name="subscription_duration_positive"),
            models.CheckConstraint(condition=models.Q(effective_until__isnull=True) | models.Q(effective_until__gt=models.F("effective_from")), name="subscription_plan_valid_period"),
        ]


class PlatformChangeRequest(models.Model):
    """Two-person approval envelope for sensitive platform-wide commercial changes."""
    class Category(models.TextChoices):
        COMMISSION = "commission", "پورسانت"
        SUBSCRIPTION = "subscription", "اشتراک"
        PLATFORM_DISCOUNT = "platform_discount", "تخفیف پلتفرم"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"
        CANCELLED = "cancelled", "لغوشده"
        APPLIED = "applied", "اجراشده"

    category = models.CharField(max_length=24, choices=Category.choices, db_index=True)
    action = models.CharField(max_length=24)
    payload = models.JSONField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="platform_change_requests")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="approved_platform_change_requests")
    rejection_reason = models.TextField(blank=True)
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    applied_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.pk:
            original = PlatformChangeRequest.objects.filter(pk=self.pk).values(
                "category", "action", "payload", "requested_by_id", "requested_at"
            ).first()
            if original and any(
                original[field] != getattr(self, field)
                for field in ("category", "action", "payload", "requested_by_id", "requested_at")
            ):
                raise RuntimeError("Submitted platform change request details are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Platform change requests cannot be deleted.")

    class Meta:
        ordering = ["-requested_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(approved_by__isnull=True) | ~models.Q(approved_by=models.F("requested_by")), name="platform_change_two_distinct_admins"),
        ]
        indexes = [models.Index(fields=["category", "status", "requested_at"])]
        permissions = [
            ("submit_commission_change", "ثبت درخواست تغییر پورسانت"),
            ("approve_commission_change", "تأیید تغییر پورسانت"),
            ("submit_subscription_change", "ثبت درخواست تغییر اشتراک"),
            ("approve_subscription_change", "تأیید تغییر اشتراک"),
            ("submit_platform_discount_change", "ثبت درخواست تخفیف پلتفرم"),
            ("approve_platform_discount_change", "تأیید تغییر تخفیف پلتفرم"),
        ]


class PlatformChangeDecision(models.Model):
    """Append-only audit trail for every decision on a two-person change request."""
    request = models.ForeignKey(PlatformChangeRequest, on_delete=models.PROTECT, related_name="decisions")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="platform_change_decisions")
    decision = models.CharField(max_length=12, choices=[("approved", "تأیید"), ("rejected", "رد"), ("cancelled", "لغو")])
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk and PlatformChangeDecision.objects.filter(pk=self.pk).exists():
            raise RuntimeError("Platform change decisions are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Platform change decisions cannot be deleted.")


class PlatformAdminAccount(models.Model):
    """The two independent primary platform administrators."""
    class Slot(models.TextChoices):
        FIRST = "first", "مدیر اصلی اول"
        SECOND = "second", "مدیر اصلی دوم"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_admin_account"
    )
    slot = models.CharField(max_length=8, choices=Slot.choices, unique=True)
    display_name = models.CharField(max_length=120, blank=True)
    position = models.CharField(max_length=120, blank=True, default="")
    bio = models.CharField(max_length=1000, blank=True, default="")
    avatar_url = models.URLField(max_length=500, blank=True, default="")
    profile_completed = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.display_name or self.user.get_username()

    def save(self, *args, **kwargs):
        if self.pk:
            original = PlatformAdminAccount.objects.filter(pk=self.pk).values("user_id", "slot").first()
            if original and (original["user_id"] != self.user_id or original["slot"] != self.slot):
                raise RuntimeError("Primary platform admin identity and slot cannot be reassigned.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Primary platform admin accounts cannot be deleted.")


class PlatformAdminGrant(models.Model):
    """A narrowly scoped, revocable permission delegated by a primary admin."""
    class Permission(models.TextChoices):
        SUBMIT_COMMISSION = "marketplace.submit_commission_change", "ثبت درخواست پورسانت"
        APPROVE_COMMISSION = "marketplace.approve_commission_change", "تأیید پورسانت"
        SUBMIT_SUBSCRIPTION = "marketplace.submit_subscription_change", "ثبت درخواست اشتراک"
        APPROVE_SUBSCRIPTION = "marketplace.approve_subscription_change", "تأیید اشتراک"
        SUBMIT_PLATFORM_DISCOUNT = "marketplace.submit_platform_discount_change", "ثبت درخواست تخفیف پلتفرم"
        APPROVE_PLATFORM_DISCOUNT = "marketplace.approve_platform_discount_change", "تأیید تخفیف پلتفرم"
        SUBMIT_EMPLOYEE_REQUEST = "marketplace.submit_employee_request", "ثبت درخواست کارمند"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_admin_grants"
    )
    permission_code = models.CharField(max_length=64, choices=Permission.choices)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="issued_platform_admin_grants"
    )
    granted_at = models.DateTimeField(auto_now_add=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="revoked_platform_admin_grants"
    )
    revoked_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "permission_code"],
                condition=models.Q(revoked_at__isnull=True),
                name="uniq_active_platform_admin_grant",
            ),
            models.CheckConstraint(
                condition=(models.Q(revoked_at__isnull=True, revoked_by__isnull=True) |
                           models.Q(revoked_at__isnull=False, revoked_by__isnull=False)),
                name="platform_grant_revocation_actor_pair",
            ),
        ]
        indexes = [models.Index(fields=["user", "permission_code", "revoked_at"])]

    def save(self, *args, **kwargs):
        if self.pk:
            original = PlatformAdminGrant.objects.filter(pk=self.pk).values(
                "user_id", "permission_code", "granted_by_id", "granted_at",
                "revoked_at", "revoked_by_id"
            ).first()
            if original:
                immutable = ("user_id", "permission_code", "granted_by_id", "granted_at")
                if any(original[field] != getattr(self, field) for field in immutable):
                    raise RuntimeError("Delegated permission grant details are immutable.")
                if original["revoked_at"] is not None and (
                    original["revoked_at"] != self.revoked_at or
                    original["revoked_by_id"] != self.revoked_by_id
                ):
                    raise RuntimeError("A revoked permission grant cannot be reactivated or rewritten.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Platform admin grants are revoked, never deleted.")


class StoreMembership(models.Model):
    """Access for a collaborator, scoped to one store only."""
    PERMISSION_CHOICES = [
        ("view_store", "مشاهده اطلاعات فروشگاه"),
        ("manage_store_profile", "ویرایش اطلاعات فروشگاه"),
        ("view_products", "مشاهده محصولات"),
        ("manage_products", "مدیریت محصولات"),
        ("manage_inventory", "مدیریت موجودی"),
        ("manage_orders", "مدیریت سفارش‌ها"),
        ("manage_members", "مدیریت اعضا"),
        ("view_reports", "مشاهده گزارش‌ها"),
        ("manage_discounts", "مدیریت کدهای تخفیف"),
    ]
    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="store_memberships")
    permissions = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="store_invitations_sent")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["seller", "user"], name="uniq_store_membership_user"),
        ]
        indexes = [
            models.Index(fields=["user", "is_active"], name="store_member_user_active_idx"),
            models.Index(fields=["seller", "is_active"], name="store_member_store_active_idx"),
        ]

    def save(self, *args, **kwargs):
        allowed = {code for code, _label in self.PERMISSION_CHOICES}
        if not isinstance(self.permissions, list) or len(self.permissions) != len(set(self.permissions)) or any(code not in allowed for code in self.permissions):
            raise ValueError("Invalid store permission set.")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user_id} @ {self.seller_id}"


class StoreAccessAudit(models.Model):
    """Append-only audit trail for membership and permission changes."""
    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="access_audit")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="store_access_actions")
    target_user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="store_access_audit")
    action = models.CharField(max_length=40)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["seller", "-created_at"], name="store_access_audit_idx")]

    def save(self, *args, **kwargs):
        if self.pk and StoreAccessAudit.objects.filter(pk=self.pk).exists():
            raise RuntimeError("Store access audit records are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Store access audit records cannot be deleted.")


class InventoryMovement(models.Model):
    """Immutable stock adjustment ledger for a store product."""
    class Reason(models.TextChoices):
        INITIAL = "initial", "ثبت اولیه"
        RESTOCK = "restock", "تأمین موجودی"
        CORRECTION = "correction", "اصلاح شمارش"
        DAMAGED = "damaged", "کالای آسیب‌دیده"
        RETURNED = "returned", "مرجوعی قابل فروش"
        OTHER = "other", "سایر"
        ORDER_RESERVED = "order_reserved", "رزرو سفارش"
        ORDER_RELEASED = "order_released", "آزادسازی رزرو سفارش"

    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="inventory_movements")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="inventory_movements")
    variant = models.ForeignKey("ProductVariant", null=True, blank=True, on_delete=models.PROTECT, related_name="inventory_movements")
    order_item = models.ForeignKey("OrderItem", null=True, blank=True, on_delete=models.PROTECT, related_name="inventory_movements")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="inventory_movements")
    quantity_delta = models.IntegerField()
    quantity_before = models.PositiveIntegerField()
    quantity_after = models.PositiveIntegerField()
    reason = models.CharField(max_length=16, choices=Reason.choices)
    note = models.CharField(max_length=500, blank=True)
    idempotency_key = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["seller", "idempotency_key"], name="uniq_inventory_store_idempotency"),
            models.CheckConstraint(condition=~models.Q(quantity_delta=0), name="inventory_delta_nonzero"),
            models.CheckConstraint(condition=models.Q(quantity_after__gte=0), name="inventory_after_nonnegative"),
        ]
        indexes = [
            models.Index(fields=["seller", "-created_at"], name="inventory_store_created_idx"),
            models.Index(fields=["product", "-created_at"], name="inventory_product_created_idx"),
        ]

    def save(self, *args, **kwargs):
        if self.pk and InventoryMovement.objects.filter(pk=self.pk).exists():
            raise RuntimeError("Inventory movement records are immutable.")
        if self.quantity_before + self.quantity_delta != self.quantity_after:
            raise ValueError("Inventory movement quantities do not reconcile.")
        if self.quantity_after < 0 or self.quantity_delta == 0:
            raise ValueError("Invalid inventory movement.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Inventory movement records cannot be deleted.")


class PlatformEquityConfiguration(models.Model):
    """One-time initialization of the platform's internal share register."""
    singleton_key = models.CharField(max_length=16, unique=True, default="platform", editable=False)
    total_shares = models.PositiveBigIntegerField(default=10000)
    initialized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_equity_configurations"
    )
    initialized_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk and PlatformEquityConfiguration.objects.filter(pk=self.pk).exists():
            raise RuntimeError("Platform equity configuration is immutable after initialization.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Platform equity configuration cannot be deleted.")


class PlatformEquityHolding(models.Model):
    """Current internal share balance for one platform stakeholder."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_equity_holding"
    )
    shares = models.PositiveBigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(shares__gte=0), name="platform_equity_shares_nonnegative"),
        ]

    def delete(self, *args, **kwargs):
        raise RuntimeError("Platform equity holdings cannot be deleted; use an approved transfer.")


class PlatformEquityTransferRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        APPROVED = "approved", "تأیید و اجراشده"
        REJECTED = "rejected", "ردشده"

    from_holder = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_equity_transfers_out"
    )
    to_holder = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_equity_transfers_in"
    )
    shares = models.PositiveBigIntegerField()
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_equity_transfer_requests"
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="platform_equity_transfer_decisions"
    )
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    note = models.CharField(max_length=500, blank=True)
    decision_note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=~models.Q(from_holder=models.F("to_holder")), name="platform_equity_transfer_distinct_holders"),
            models.CheckConstraint(condition=models.Q(decided_by__isnull=True) | ~models.Q(decided_by=models.F("requested_by")), name="platform_equity_transfer_two_admins"),
            models.CheckConstraint(condition=models.Q(shares__gt=0), name="platform_equity_transfer_positive_shares"),
        ]
        indexes = [models.Index(fields=["status", "-created_at"], name="eq_transfer_status_idx")]

    def save(self, *args, **kwargs):
        if self.pk:
            original = PlatformEquityTransferRequest.objects.filter(pk=self.pk).values(
                "from_holder_id", "to_holder_id", "shares", "requested_by_id", "created_at",
                "status", "decided_by_id", "reviewed_at", "decision_note",
            ).first()
            if original:
                immutable = ("from_holder_id", "to_holder_id", "shares", "requested_by_id", "created_at")
                if any(original[field] != getattr(self, field) for field in immutable):
                    raise RuntimeError("Platform equity transfer request details are immutable.")
                if original["status"] != self.Status.PENDING:
                    raise RuntimeError("A decided platform equity transfer cannot be rewritten.")
                if self.status == self.Status.PENDING:
                    if self.decided_by_id is not None or self.reviewed_at is not None or self.decision_note:
                        raise RuntimeError("Pending transfers cannot contain decision metadata.")
                elif self.status in {self.Status.APPROVED, self.Status.REJECTED}:
                    if self.decided_by_id is None or self.reviewed_at is None:
                        raise RuntimeError("A terminal transfer decision requires an actor and timestamp.")
                else:
                    raise RuntimeError("Invalid platform equity transfer state transition.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Platform equity transfer requests cannot be deleted.")


class PlatformEquityDecision(models.Model):
    request = models.ForeignKey(
        PlatformEquityTransferRequest, on_delete=models.PROTECT,
        related_name="decisions"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_equity_decisions"
    )
    decision = models.CharField(max_length=12, choices=[
        ("approved", "تأیید"), ("rejected", "رد")
    ])
    note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk and PlatformEquityDecision.objects.filter(pk=self.pk).exists():
            raise RuntimeError("Platform equity decisions are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Platform equity decisions cannot be deleted.")




class PlatformEquityInitializationProposal(models.Model):
    """Two-person approval workflow for the one-time share register setup."""
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_equity_initialization_proposals",
    )
    total_shares = models.PositiveBigIntegerField()
    first_shares = models.PositiveBigIntegerField()
    second_shares = models.PositiveBigIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    note = models.CharField(max_length=500, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="platform_equity_initialization_decisions",
    )
    decision_note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(total_shares__gt=0), name="equity_proposal_total_positive"),
            models.CheckConstraint(condition=models.Q(first_shares__gte=0), name="equity_proposal_first_nonnegative"),
            models.CheckConstraint(condition=models.Q(second_shares__gte=0), name="equity_proposal_second_nonnegative"),
            models.UniqueConstraint(fields=["status"], condition=models.Q(status="pending"), name="one_pending_equity_initialization"),
            models.CheckConstraint(condition=models.Q(decided_by__isnull=True) | ~models.Q(decided_by=models.F("requested_by")), name="equity_proposal_two_admins"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            old = type(self).objects.filter(pk=self.pk).values(
                "requested_by_id", "total_shares", "first_shares", "second_shares",
                "note", "status", "decided_by_id", "decided_at", "decision_note",
            ).first()
            if old:
                immutable = ("requested_by_id", "total_shares", "first_shares", "second_shares", "note")
                if any(old[key] != getattr(self, key) for key in immutable):
                    raise RuntimeError("Equity initialization proposal details are immutable.")
                if old["status"] != self.Status.PENDING:
                    raise RuntimeError("A decided equity initialization proposal cannot be rewritten.")
                if self.status == self.Status.PENDING and (self.decided_by_id or self.decided_at or self.decision_note):
                    raise RuntimeError("Pending proposals cannot contain decision metadata.")
                if self.status in {self.Status.APPROVED, self.Status.REJECTED} and (not self.decided_by_id or not self.decided_at):
                    raise RuntimeError("A final proposal decision requires an actor and timestamp.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Equity initialization proposals cannot be deleted.")



class PlatformEquityLedgerEntry(models.Model):
    """Immutable, append-only balance history for the platform equity register."""
    class EntryType(models.TextChoices):
        INITIAL_ALLOCATION = "initial_allocation", "تخصیص اولیه"
        TRANSFER_OUT = "transfer_out", "انتقال خروجی"
        TRANSFER_IN = "transfer_in", "انتقال ورودی"

    holder = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_equity_ledger_entries",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="performed_platform_equity_ledger_entries",
    )
    transfer = models.ForeignKey(
        PlatformEquityTransferRequest, null=True, blank=True,
        on_delete=models.PROTECT, related_name="ledger_entries",
    )
    entry_type = models.CharField(max_length=24, choices=EntryType.choices)
    shares_delta = models.BigIntegerField()
    balance_before = models.PositiveBigIntegerField()
    balance_after = models.PositiveBigIntegerField()
    note = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [
            models.Index(fields=["holder", "-created_at"], name="equity_ledger_holder_date_idx"),
            models.Index(fields=["transfer"], name="equity_ledger_transfer_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(balance_after=models.F("balance_before") + models.F("shares_delta")),
                name="equity_ledger_balance_reconciles",
            ),
            models.CheckConstraint(
                condition=~models.Q(shares_delta=0),
                name="equity_ledger_nonzero_delta",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise RuntimeError("Platform equity ledger entries are immutable.")
        if self.balance_before + self.shares_delta != self.balance_after or self.balance_after < 0:
            raise ValueError("Platform equity ledger entry does not reconcile.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Platform equity ledger entries cannot be deleted.")


class PlatformEmployeeRequest(models.Model):
    """A staff-submitted request routed to the two primary platform administrators."""
    class Category(models.TextChoices):
        WORK = "work", "امور کاری"
        LEAVE = "leave", "مرخصی"
        PAYMENT = "payment", "حقوق و پرداخت"
        EQUIPMENT = "equipment", "تجهیزات"
        ACCESS = "access", "دسترسی"
        OTHER = "other", "سایر"

    class Priority(models.TextChoices):
        NORMAL = "normal", "معمولی"
        HIGH = "high", "زیاد"
        URGENT = "urgent", "فوری"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_employee_requests"
    )
    category = models.CharField(max_length=16, choices=Category.choices)
    subject = models.CharField(max_length=180)
    body = models.TextField(max_length=5000)
    priority = models.CharField(max_length=8, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    resolution = models.CharField(max_length=1500, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="decided_employee_requests"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"], name="platform_emp_req_status_idx"),
            models.Index(fields=["submitted_by", "-created_at"], name="platform_emp_req_user_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(status="pending", decided_by__isnull=True, decided_at__isnull=True)
                    | models.Q(status__in=["approved", "rejected"], decided_by__isnull=False, decided_at__isnull=False)
                ),
                name="emp_req_decision_state_chk",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).values(
                "submitted_by_id", "category", "subject", "body", "priority", "created_at"
            ).first()
            if original and any(
                original[field] != getattr(self, field)
                for field in ("submitted_by_id", "category", "subject", "body", "priority", "created_at")
            ):
                raise ValidationError("جزئیات درخواست پس از ثبت قابل تغییر نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("درخواست‌های کارکنان قابل حذف نیستند.")


class PlatformEmployeeRequestDecision(models.Model):
    request = models.ForeignKey(
        PlatformEmployeeRequest, on_delete=models.PROTECT, related_name="decisions"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="platform_employee_request_decisions"
    )
    decision = models.CharField(max_length=10, choices=[
        ("approved", "تأیید"), ("rejected", "رد")
    ])
    resolution = models.CharField(max_length=1500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["request"], name="uniq_platform_emp_req_decision"),
        ]

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("سوابق تصمیم‌گیری درخواست قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("سوابق تصمیم‌گیری درخواست قابل حذف نیست.")
