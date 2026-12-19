import uuid
from django.conf import settings
from django.db import models

class AgreementTemplate(models.Model):
    class Type(models.TextChoices):
        NDA = "nda", "توافق محرمانگی"
        COLLABORATION = "collaboration", "توافق همکاری"
        OTHER = "other", "سایر"
    title = models.CharField(max_length=180)
    agreement_type = models.CharField(max_length=20, choices=Type.choices)
    version = models.PositiveIntegerField(default=1)
    body = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["agreement_type", "version"], name="unique_agreement_template_version")]

class Agreement(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PENDING = "pending", "در انتظار پذیرش"
        ACCEPTED = "accepted", "پذیرفته‌شده"
        DECLINED = "declined", "ردشده"
        EXPIRED = "expired", "منقضی"
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    template = models.ForeignKey(AgreementTemplate, on_delete=models.PROTECT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="agreements_created")
    title = models.CharField(max_length=180)
    body_snapshot = models.TextField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class AgreementParty(models.Model):
    agreement = models.ForeignKey(Agreement, on_delete=models.CASCADE, related_name="parties")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    accepted_at = models.DateTimeField(null=True, blank=True)
    declined_at = models.DateTimeField(null=True, blank=True)
    signature_method = models.CharField(max_length=30, blank=True)
    signature_reference = models.CharField(max_length=120, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["agreement", "user"], name="unique_agreement_party")]
