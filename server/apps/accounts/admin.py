from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, SecurityAuditEvent, UserSession, PlatformAdminMessage

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("پروفایل ایده‌آفرین", {
        "fields": ("public_id", "display_name", "phone_number", "phone_verified", "roles", "is_profile_complete")
    }),)
    readonly_fields = ("public_id",)
    list_display = ("username", "display_name", "email", "phone_number", "is_staff")


@admin.register(SecurityAuditEvent)
class SecurityAuditEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "event_type", "success", "ip_address")
    list_filter = ("event_type", "success", "created_at")
    search_fields = ("user__username", "user__email", "ip_address", "user_agent")
    readonly_fields = (
        "public_id", "user", "event_type", "success", "ip_address",
        "user_agent", "details", "created_at",
    )
    ordering = ("-created_at",)
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "created_at", "last_seen_at", "expires_at", "revoked_at", "ip_address")
    list_filter = ("revoked_at", "created_at", "expires_at")
    search_fields = ("user__username", "user__email", "ip_address", "user_agent")
    readonly_fields = (
        "id", "user", "refresh_jti", "ip_address", "user_agent",
        "created_at", "last_seen_at", "expires_at", "revoked_at",
    )
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformAdminMessage)
class PlatformAdminMessageAdmin(admin.ModelAdmin):
    list_display = ("created_at", "sender", "recipient", "read_at")
    search_fields = ("sender__username", "recipient__username", "body")
    readonly_fields = ("sender", "recipient", "body", "created_at", "read_at")
    ordering = ("-created_at",)

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
