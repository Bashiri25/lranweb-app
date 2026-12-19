from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import SecurityAuditEvent, User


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
