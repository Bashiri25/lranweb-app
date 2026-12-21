from rest_framework import serializers
from .models import SecureDocument, DocumentAccess

class SecureDocumentSerializer(serializers.ModelSerializer):
    # فایل فقط قابل ارسال است؛ URL عمومی فایل به پاسخ API اضافه نمی‌شود.
    file = serializers.FileField(write_only=True, required=False)
    def validate_file(self, uploaded_file):
        from django.conf import settings
        maximum = getattr(settings, "PRIVATE_DOCUMENT_MAX_UPLOAD_BYTES", 25 * 1024 * 1024)
        if uploaded_file.size > maximum:
            raise serializers.ValidationError("حجم فایل از سقف مجاز بیشتر است.")
        return uploaded_file

    class Meta:
        model = SecureDocument
        fields = ["public_id", "title", "description", "file", "classification", "is_active", "created_at", "updated_at"]
        read_only_fields = ["public_id", "is_active", "created_at", "updated_at"]

class DocumentAccessSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.public_id", read_only=True)
    class Meta:
        model = DocumentAccess
        fields = ["id", "user_id", "expires_at", "revoked_at", "created_at"]
        read_only_fields = fields
