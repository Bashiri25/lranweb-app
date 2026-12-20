import uuid
from django.conf import settings
from django.db import models

class SellerProfile(models.Model):
    class SellerType(models.TextChoices):
        INDIVIDUAL = "individual", "شخص حقیقی"
        BUSINESS = "business", "کسب‌وکار"
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="seller_profile")
    seller_type = models.CharField(max_length=12, choices=SellerType.choices, default=SellerType.INDIVIDUAL)
    store_name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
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
    total_amount = models.PositiveBigIntegerField(default=0)
    subtotal_amount = models.PositiveBigIntegerField(default=0)
    discount_amount = models.PositiveBigIntegerField(default=0)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    commission_amount = models.PositiveBigIntegerField(default=0)
    commission_pricing_at = models.DateTimeField(null=True, blank=True)
    discount_code = models.ForeignKey("commercial.DiscountCode", on_delete=models.PROTECT, null=True, blank=True, related_name="marketplace_orders")
    currency = models.CharField(max_length=3, default="IRR")
    shipping_name = models.CharField(max_length=120)
    shipping_phone = models.CharField(max_length=20)
    shipping_address = models.TextField()
    shipping_postal_code = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self): return str(self.public_id)

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="order_items")
    product_title = models.CharField(max_length=180)
    unit_price = models.PositiveBigIntegerField()
    quantity = models.PositiveIntegerField()
    line_total = models.PositiveBigIntegerField()
    discount_amount = models.PositiveBigIntegerField(default=0)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    commission_amount = models.PositiveBigIntegerField(default=0)
    commission_rule = models.ForeignKey("commercial.CommissionRule", on_delete=models.PROTECT, null=True, blank=True, related_name="marketplace_order_items")
    fulfillment_status = models.CharField(max_length=12, choices=[("unfulfilled", "در انتظار آماده‌سازی"), ("processing", "در حال آماده‌سازی"), ("shipped", "ارسال‌شده"), ("delivered", "تحویل‌شده")], default="unfulfilled")
    shipment_reference = models.CharField(max_length=160, blank=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="order_item_quantity_positive")]

class SellerSettlement(models.Model):
    class Status(models.TextChoices):
        ON_HOLD = "on_hold", "در انتظار تکمیل سفارش"
        AVAILABLE = "available", "آماده تسویه"
        PAID = "paid", "تسویه‌شده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="seller_settlements")
    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="settlements")
    gross_amount = models.PositiveBigIntegerField()
    discount_amount = models.PositiveBigIntegerField(default=0)
    commission_amount = models.PositiveBigIntegerField(default=0)
    net_amount = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="IRR")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ON_HOLD)
    payout_reference = models.CharField(max_length=160, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["order", "seller"], name="marketplace_order_seller_settlement_uniq"),
            models.CheckConstraint(condition=models.Q(net_amount__lte=models.F("gross_amount")), name="settlement_net_lte_gross"),
        ]
        indexes = [models.Index(fields=["seller", "status", "-created_at"], name="market_settle_seller_idx")]


class PlatformRevenueEntry(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="platform_revenue")
    commission_amount = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="IRR")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["currency", "-created_at"], name="market_revenue_currency_idx")]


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
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.CREATED)
    idempotency_key = models.CharField(max_length=100, unique=True)
    provider_reference = models.CharField(max_length=160, blank=True)
    failure_reason = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["order", "status"])]
        constraints = [models.UniqueConstraint(
            fields=["provider", "provider_reference"],
            condition=~models.Q(provider_reference=""),
            name="marketplace_provider_reference_uniq",
        )]
