from django.contrib import admin
from .models import AgreementTemplate, Agreement, AgreementParty


@admin.register(AgreementTemplate)
class AgreementTemplateAdmin(admin.ModelAdmin):
    list_display = ("title", "agreement_type", "version", "is_active", "created_at")
    list_filter = ("agreement_type", "is_active")
    search_fields = ("title",)
    readonly_fields = ("created_at",)


class SuperuserAgreementReadOnlyAdmin(admin.ModelAdmin):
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


@admin.register(Agreement)
class AgreementAdmin(SuperuserAgreementReadOnlyAdmin):
    list_display = ("title", "template", "created_by", "status", "expires_at", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("title", "created_by__username")
    fields = ("public_id", "template", "created_by", "title", "status", "expires_at", "created_at")
    readonly_fields = fields


@admin.register(AgreementParty)
class AgreementPartyAdmin(SuperuserAgreementReadOnlyAdmin):
    list_display = ("agreement", "user", "accepted_at", "declined_at")
    list_filter = ("accepted_at", "declined_at")
    search_fields = ("agreement__title", "user__username")
    fields = ("agreement", "user", "accepted_at", "declined_at")
    readonly_fields = fields
