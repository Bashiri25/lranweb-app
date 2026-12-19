import uuid
from django.conf import settings
from django.db import models

class AIProvider(models.Model):
    """تنظیمات ارائه‌دهنده؛ کلید API فقط از متغیر محیطی خوانده می‌شود."""
    code = models.SlugField(max_length=40, unique=True)
    display_name = models.CharField(max_length=100)
    base_url = models.URLField(blank=True)
    model_name = models.CharField(max_length=120)
    # قیمت به ازای یک میلیون توکن؛ صفر یعنی قیمت نامشخص و استفاده از مدل ممنوع است.
    input_cost_per_million = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    output_cost_per_million = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    is_enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.display_name

class AIUsage(models.Model):
    class Status(models.TextChoices):
        ACCEPTED = "accepted", "پذیرفته‌شده"
        SUCCEEDED = "succeeded", "موفق"
        FAILED = "failed", "ناموفق"
        BLOCKED = "blocked", "مسدودشده"
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    provider_code = models.CharField(max_length=40)
    model_name = models.CharField(max_length=120)
    feature = models.CharField(max_length=60)
    privacy_level = models.CharField(max_length=20, default="normal")
    prompt_chars = models.PositiveIntegerField(default=0)
    response_chars = models.PositiveIntegerField(default=0)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    estimated_cost = models.DecimalField(max_digits=14, decimal_places=8, default=0)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACCEPTED)
    error_code = models.CharField(max_length=60, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
