from pathlib import Path
from rest_framework import serializers
from .models import SecureDocument, DocumentAccess

class SecureDocumentSerializer(serializers.ModelSerializer):
    # فایل فقط قابل ارسال است؛ URL عمومی فایل به پاسخ API اضافه نمی‌شود.
    file = serializers.FileField(write_only=True, required=False)

    MAX_FILE_SIZE = 25 * 1024 * 1024
    ALLOWED_EXTENSIONS = {
        ".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt", ".csv",
        ".docx", ".xlsx", ".pptx", ".odt", ".ods", ".rtf",
    }

    def validate_file(self, uploaded_file):
        suffix = Path(uploaded_file.name).suffix.lower()
        if suffix not in self.ALLOWED_EXTENSIONS:
            raise serializers.ValidationError("نوع فایل مجاز نیست.")
        if uploaded_file.size > self.MAX_FILE_SIZE:
            raise serializers.ValidationError("حجم فایل نباید بیشتر از ۲۵ مگابایت باشد.")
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
