import uuid
from django.conf import settings
from django.db import models

class Notification(models.Model):
    class Type(models.TextChoices):
        SYSTEM = "system", "سیستمی"
        IDEA = "idea", "ایده"
        TEAM = "team", "تیم"
        SERVICE = "service", "خدمات"
        ORDER = "order", "سفارش"
        MESSAGE = "message", "پیام"
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="triggered_notifications")
    notification_type = models.CharField(max_length=12, choices=Type.choices, default=Type.SYSTEM)
    title = models.CharField(max_length=180)
    body = models.CharField(max_length=500, blank=True)
    target_type = models.CharField(max_length=60, blank=True)
    target_id = models.CharField(max_length=80, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read", "-created_at"])]
    def __str__(self): return self.title
