from django.contrib import admin
from .models import SecureDocument, DocumentAccess, DocumentAuditLog


class SuperuserOnlyReadOnlyAdmin(admin.ModelAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SecureDocument)
class SecureDocumentAdmin(SuperuserOnlyReadOnlyAdmin):
    list_display = ("title", "owner", "classification", "is_active", "created_at")
    list_filter = ("classification", "is_active", "created_at")
    search_fields = ("title", "owner__username")
    readonly_fields = tuple(field.name for field in SecureDocument._meta.fields)
    # مسیر فایل خصوصی عمداً در فهرست و فرم مدیریت نمایش داده نمی‌شود.
    fields = ("public_id", "owner", "title", "description", "classification",
              "is_active", "created_at", "updated_at")


@admin.register(DocumentAccess)
class DocumentAccessAdmin(SuperuserOnlyReadOnlyAdmin):
    list_display = ("document", "user", "granted_by", "expires_at", "revoked_at")
    list_filter = ("expires_at", "revoked_at")
    readonly_fields = tuple(field.name for field in DocumentAccess._meta.fields)


@admin.register(DocumentAuditLog)
class DocumentAuditLogAdmin(SuperuserOnlyReadOnlyAdmin):
    list_display = ("document", "actor", "action", "created_at")
    list_filter = ("action", "created_at")
    readonly_fields = tuple(field.name for field in DocumentAuditLog._meta.fields)
