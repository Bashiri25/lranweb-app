from django.conf import settings
from rest_framework import serializers
from .antivirus import scan_uploaded_file, MalwareDetected, AntivirusUnavailable
from .models import SecureDocument, DocumentAccess

class SecureDocumentSerializer(serializers.ModelSerializer):
    # فایل فقط قابل ارسال است؛ URL عمومی فایل به پاسخ API اضافه نمی‌شود.
    file = serializers.FileField(write_only=True, required=False)
    def validate_file(self, uploaded_file):
        if uploaded_file.size > settings.MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("حجم فایل از سقف مجاز بیشتر است.")
        try:
            scan_uploaded_file(uploaded_file)
        except MalwareDetected:
            raise serializers.ValidationError("فایل به‌دلیل شناسایی بدافزار پذیرفته نشد.")
        except AntivirusUnavailable:
            raise serializers.ValidationError("اسکنر امنیتی در دسترس نیست؛ فایل برای حفظ امنیت ذخیره نشد.")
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
