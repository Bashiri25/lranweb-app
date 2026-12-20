from django import forms
from django.conf import settings
from django.contrib import admin

from .antivirus import AntivirusUnavailable, MalwareDetected, scan_uploaded_file
from .models import SecureDocument, DocumentAccess, DocumentAuditLog


class SecureDocumentAdminForm(forms.ModelForm):
    class Meta:
        model = SecureDocument
        fields = "__all__"

    def clean_file(self):
        uploaded = self.cleaned_data.get("file")
        if uploaded and not getattr(uploaded, "_committed", False):
            if uploaded.size > settings.MAX_UPLOAD_BYTES:
                raise forms.ValidationError("حجم فایل از سقف مجاز بیشتر است.")
            try:
                scan_uploaded_file(uploaded)
            except MalwareDetected:
                raise forms.ValidationError("فایل به‌دلیل شناسایی بدافزار پذیرفته نشد.")
            except AntivirusUnavailable:
                raise forms.ValidationError("اسکنر امنیتی در دسترس نیست؛ فایل ذخیره نشد.")
        return uploaded


@admin.register(SecureDocument)
class SecureDocumentAdmin(admin.ModelAdmin):
    form = SecureDocumentAdminForm
    list_display = ("title", "owner", "classification", "is_active", "created_at")
    list_filter = ("classification", "is_active", "created_at")
    search_fields = ("title", "owner__username")


admin.site.register(DocumentAccess)
admin.site.register(DocumentAuditLog)
