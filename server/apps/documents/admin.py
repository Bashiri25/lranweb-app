from django.conf import settings
from django.contrib import admin
from django.core.exceptions import ValidationError

from .antivirus import AntivirusUnavailable, MalwareDetected, scan_uploaded_file
from .models import SecureDocument, DocumentAccess, DocumentAuditLog


@admin.register(SecureDocument)
class SecureDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "classification", "is_active", "created_at")
    list_filter = ("classification", "is_active", "created_at")
    search_fields = ("title", "owner__username")

    def save_model(self, request, obj, form, change):
        if obj.file and not obj.file._committed:
            if obj.file.size > settings.MAX_UPLOAD_BYTES:
                raise ValidationError({"file": "حجم فایل از سقف مجاز بیشتر است."})
            try:
                scan_uploaded_file(obj.file)
            except MalwareDetected:
                raise ValidationError({"file": "فایل به‌دلیل شناسایی بدافزار پذیرفته نشد."})
            except AntivirusUnavailable:
                raise ValidationError({"file": "اسکنر امنیتی در دسترس نیست؛ فایل ذخیره نشد."})
        super().save_model(request, obj, form, change)


admin.site.register(DocumentAccess)
admin.site.register(DocumentAuditLog)
