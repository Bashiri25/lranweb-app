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
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="order_item_quantity_positive")]
