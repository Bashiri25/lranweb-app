import uuid
from django.conf import settings
from django.db import models
from .storage import PrivateDocumentStorage


class SecureDocument(models.Model):
    class Classification(models.TextChoices):
        PUBLIC = "public", "عمومی"
        LIMITED = "limited", "محدود"
        CONFIDENTIAL = "confidential", "محرمانه"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="secure_documents")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    file = models.FileField(
        upload_to="secure-documents/%Y/%m/",
        storage=PrivateDocumentStorage(),
        blank=True,
    )
    classification = models.CharField(max_length=12, choices=Classification.choices, default=Classification.LIMITED)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class DocumentAccess(models.Model):
    document = models.ForeignKey(SecureDocument, on_delete=models.CASCADE, related_name="access_grants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="document_grants")
    granted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="granted_document_access")
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["document", "user"], name="unique_document_user_grant")]


class DocumentAuditLog(models.Model):
    document = models.ForeignKey(SecureDocument, on_delete=models.CASCADE, related_name="audit_logs")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=40)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
