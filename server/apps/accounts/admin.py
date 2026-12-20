from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserConnection, SecurityAuditEvent, UserSession, UserRating, UserRatingReport, UserRatingReportAppeal, UserRatingModerationAudit

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("پروفایل ایده‌آفرین", {
        "fields": ("public_id", "display_name", "headline", "bio", "skills", "profile_visibility", "phone_number", "phone_verified", "roles", "is_profile_complete")
    }),)
    readonly_fields = ("public_id",)
    list_display = ("username", "display_name", "email", "phone_number", "is_staff")


@admin.register(UserConnection)
class UserConnectionAdmin(admin.ModelAdmin):
    list_display = ("requester", "recipient", "status", "created_at", "responded_at")
    list_filter = ("status", "created_at")
    search_fields = ("requester__username", "recipient__username")
    readonly_fields = ("public_id", "created_at", "updated_at")



@admin.register(SecurityAuditEvent)
class SecurityAuditEventAdmin(admin.ModelAdmin):
    list_display = ("user", "event_type", "success", "ip_address", "created_at")
    list_filter = ("event_type", "success", "created_at")
    search_fields = ("user__username", "user__email", "ip_address")
    readonly_fields = (
        "public_id", "user", "event_type", "success", "ip_address",
        "user_agent", "details", "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "session_id", "device", "is_active", "created_at", "revoked_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("user__username", "user__email", "session_id")
    readonly_fields = ("session_id", "user", "device", "created_at", "revoked_at", "is_active")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(UserRating)
class UserRatingAdmin(admin.ModelAdmin):
    list_display = ("subject", "author", "score", "is_hidden", "created_at")
    list_filter = ("score", "is_hidden", "created_at")
    search_fields = ("subject__username", "author__username", "reason")
    readonly_fields = ("public_id", "connection", "author", "subject", "score", "reason", "response", "responded_at", "created_at", "updated_at")
    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(UserRatingReport)
class UserRatingReportAdmin(admin.ModelAdmin):
    list_display = ("rating", "reporter", "status", "reviewer", "created_at", "reviewed_at")
    list_filter = ("status", "created_at")
    search_fields = ("reason", "review_note", "reporter__username", "rating__author__username", "rating__subject__username")
    readonly_fields = tuple(field.name for field in UserRatingReport._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(UserRatingReportAppeal)
class UserRatingReportAppealAdmin(admin.ModelAdmin):
    list_display = ("report", "appellant", "status", "reviewer", "created_at", "reviewed_at")
    list_filter = ("status", "created_at")
    search_fields = ("body", "review_note", "appellant__username")
    readonly_fields = tuple(field.name for field in UserRatingReportAppeal._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(UserRatingModerationAudit)
class UserRatingModerationAuditAdmin(admin.ModelAdmin):
    list_display = ("report", "actor", "action", "created_at")
    list_filter = ("action", "created_at")
    readonly_fields = tuple(field.name for field in UserRatingModerationAudit._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
