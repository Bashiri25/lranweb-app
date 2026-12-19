from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, SecurityAuditEvent


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("پروفایل ایده‌آفرین", {
        "fields": ("public_id", "display_name", "phone_number", "phone_verified", "roles", "is_profile_complete")
    }),)
    readonly_fields = ("public_id", "created_at", "updated_at")
    list_display = ("username", "display_name", "is_active", "is_staff", "created_at")
    list_filter = ("is_active", "is_staff", "is_superuser", "phone_verified", "is_profile_complete")
    search_fields = ("username", "display_name")
    ordering = ("-date_joined",)

    # کارکنان پشتیبانی فقط اطلاعات حداقلی حساب را می‌بینند؛ اطلاعات تماس
    # و مجوزهای مدیریتی فقط در اختیار مدیر ارشد است.
    def get_fieldsets(self, request, obj=None):
        if request.user.is_superuser:
            return super().get_fieldsets(request, obj)
        return (
            ("حساب کاربری", {"fields": ("username", "display_name", "is_active")}),
            ("وضعیت حساب", {"fields": ("is_active", "is_profile_complete")}),
            ("شناسه و سوابق", {"fields": ("public_id", "created_at", "updated_at")}),
        )

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ("public_id", "created_at", "updated_at")
        return ("username", "public_id", "created_at", "updated_at")

    def get_list_display(self, request):
        if request.user.is_superuser:
            return ("username", "display_name", "email", "phone_number", "is_active", "is_staff", "created_at")
        return ("username", "display_name", "is_active", "created_at")

    def get_search_fields(self, request):
        if request.user.is_superuser:
            return ("username", "display_name", "email", "phone_number")
        return ("username", "display_name")

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(SecurityAuditEvent)
class SecurityAuditEventAdmin(admin.ModelAdmin):
    list_display = ("event_type", "user", "success", "created_at")
    list_filter = ("event_type", "success", "created_at")
    search_fields = ("user__username", "event_type")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    readonly_fields = tuple(field.name for field in SecurityAuditEvent._meta.fields)
    fields = ("public_id", "user", "event_type", "success", "ip_address", "user_agent", "details", "created_at")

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
