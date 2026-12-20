import uuid

from django.conf import settings
from django.db import models


class Extension(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        REVIEW = "review", "در حال بررسی"
        APPROVED = "approved", "تأییدشده"
        ENABLED = "enabled", "فعال"
        DISABLED = "disabled", "غیرفعال"
        REJECTED = "rejected", "ردشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    slug = models.SlugField(max_length=80, unique=True)
    name = models.CharField(max_length=120)
    version = models.CharField(max_length=32)
    description = models.CharField(max_length=500, blank=True)
    publisher = models.CharField(max_length=120, blank=True)
    manifest = models.JSONField(default=dict, blank=True)
    settings_schema = models.JSONField(default=dict, blank=True)
    settings = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name="submitted_extensions")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name="reviewed_extensions")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "slug"]
        indexes = [models.Index(fields=["status", "updated_at"], name="extension_status_updated_idx")]

    def __str__(self):
        return f"{self.name} ({self.version})"
