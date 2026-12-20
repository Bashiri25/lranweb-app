from django.contrib import admin
from .models import SupportTicket, SupportTicketMessage, ModerationAuditLog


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
