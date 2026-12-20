from django.contrib import admin
from .models import (
    SupportTicket, SupportTicketMessage, ModerationAuditLog,
    AccountSanction, AccountSanctionAppeal, AccountSanctionAuditLog, ModerationStaffAccess, ModerationStaffAuditLog, AccountUserReport, AccountUserReportAuditLog,
)


class SupportTicketMessageInline(admin.TabularInline):
    model = SupportTicketMessage
    extra = 0
    readonly_fields = ("public_id", "sender", "body", "is_internal", "created_at")
    can_delete = False


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ("subject", "user", "kind", "priority", "status", "assigned_manager", "last_message_at")
    list_filter = ("kind", "priority", "status", "report_category", "decision", "created_at")
    search_fields = ("subject", "description", "user__username", "user__display_name")
    readonly_fields = tuple(field.name for field in SupportTicket._meta.fields)
    inlines = (SupportTicketMessageInline,)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SupportTicketMessage)
class SupportTicketMessageAdmin(admin.ModelAdmin):
    list_display = ("ticket", "sender", "is_internal", "created_at")
    list_filter = ("is_internal", "created_at")
    search_fields = ("body", "ticket__subject", "sender__username")
    readonly_fields = tuple(field.name for field in SupportTicketMessage._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False



@admin.register(ModerationAuditLog)
class ModerationAuditLogAdmin(admin.ModelAdmin):
    list_display = ("ticket", "actor", "action", "conversation", "message", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("ticket__subject", "actor__username")
    readonly_fields = tuple(field.name for field in ModerationAuditLog._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AccountSanction)
class AccountSanctionAdmin(admin.ModelAdmin):
    list_display = ("target_user", "kind", "status", "source_report", "requested_by", "approved_by", "starts_at", "expires_at")
    list_filter = ("kind", "status", "created_at")
    search_fields = ("target_user__username", "target_user__display_name", "reason")
    readonly_fields = tuple(field.name for field in AccountSanction._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AccountSanctionAppeal)
class AccountSanctionAppealAdmin(admin.ModelAdmin):
    list_display = ("sanction", "appellant", "status", "reviewer", "created_at", "reviewed_at")
    list_filter = ("status", "created_at")
    search_fields = ("appellant__username", "body", "review_note")
    readonly_fields = tuple(field.name for field in AccountSanctionAppeal._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AccountSanctionAuditLog)
class AccountSanctionAuditLogAdmin(admin.ModelAdmin):
    list_display = ("sanction", "actor", "action", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("actor__username",)
    readonly_fields = tuple(field.name for field in AccountSanctionAuditLog._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ModerationStaffAccess)
class ModerationStaffAccessAdmin(admin.ModelAdmin):
    list_display = ("user", "is_active", "can_request_sanctions", "max_duration_minutes", "assigned_by", "created_at")
    list_filter = ("is_active", "can_request_sanctions")
    search_fields = ("user__username", "user__display_name")
    readonly_fields = tuple(field.name for field in ModerationStaffAccess._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ModerationStaffAuditLog)
class ModerationStaffAuditLogAdmin(admin.ModelAdmin):
    list_display = ("staff_user", "actor", "action", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("staff_user__username", "actor__username")
    readonly_fields = tuple(field.name for field in ModerationStaffAuditLog._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AccountUserReport)
class AccountUserReportAdmin(admin.ModelAdmin):
    list_display = ("target_user", "reporter", "category", "status", "reviewer", "created_at", "reviewed_at")
    list_filter = ("category", "status", "created_at")
    search_fields = ("reason", "target_user__username", "reporter__username")
    readonly_fields = tuple(field.name for field in AccountUserReport._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AccountUserReportAuditLog)
class AccountUserReportAuditLogAdmin(admin.ModelAdmin):
    list_display = ("report", "actor", "action", "created_at")
    list_filter = ("action", "created_at")
    readonly_fields = tuple(field.name for field in AccountUserReportAuditLog._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
