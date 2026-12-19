from django.contrib import admin
from .models import (
    Organization, OrganizationMember, EquityShare, ProfitShareRule,
    Compensation, InternalServiceUsage, OrganizationFinancialEntry,
    OrganizationAuditEvent, DirectorInvestment, ShareTransferRequest, OrganizationRequest,
)


class OrganizationAuditAdminMixin:
    """ثبت نوع عملیات و نام فیلدهای تغییرکرده، بدون کپی‌کردن مقادیر حساس."""
    def save_model(self, request, obj, form, change):
        changed_fields = sorted(form.changed_data)
        if not change:
            changed_fields = [
                field.name for field in obj._meta.concrete_fields
                if field.name not in ("id", "created_at", "updated_at")
            ]
        super().save_model(request, obj, form, change)
        organization = obj if isinstance(obj, Organization) else getattr(obj, "organization", None)
        if organization:
            OrganizationAuditEvent.objects.create(
                organization=organization,
                actor=request.user,
                action="updated" if change else "created",
                model_name=obj._meta.label,
                object_id=str(obj.pk),
                summary="، ".join(changed_fields[:12]),
                changes={"changed_fields": changed_fields},
            )

    def delete_model(self, request, obj):
        organization = obj if isinstance(obj, Organization) else getattr(obj, "organization", None)
        if organization:
            OrganizationAuditEvent.objects.create(
                organization=organization,
                actor=request.user,
                action="deleted",
                model_name=obj._meta.label,
                object_id=str(obj.pk),
                summary="حذف از پنل مدیریت",
                changes={},
            )
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        # حذف گروهی نیز باید برای هر رکورد در تاریخچه ثبت شود.
        for obj in queryset.iterator():
            self.delete_model(request, obj)


@admin.register(Organization)
class OrganizationAdmin(OrganizationAuditAdminMixin, admin.ModelAdmin):
    list_display = ("name", "slug", "currency", "is_active", "created_at")
    search_fields = ("name", "slug")
    readonly_fields = ("public_id", "created_at", "updated_at")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrganizationMember)
class OrganizationMemberAdmin(OrganizationAuditAdminMixin, admin.ModelAdmin):
    list_display = ("user", "organization", "member_type", "position", "is_director", "status", "joined_on")
    list_filter = ("organization", "member_type", "is_director", "status", "department")
    search_fields = ("user__username", "user__display_name", "position", "department")
    readonly_fields = ("public_id", "created_at", "updated_at", "is_director")
    autocomplete_fields = ("user", "organization")

    def get_readonly_fields(self, request, obj=None):
        fields = ("public_id", "created_at", "updated_at")
        return fields if request.user.is_superuser else fields + ("is_director",)

    def has_delete_permission(self, request, obj=None):
        return False


class RoleProtectedFinanceAdmin(OrganizationAuditAdminMixin, admin.ModelAdmin):
    """دسترسی مالی بر اساس مجوزهای Django Group کنترل می‌شود؛ نه صرفاً is_staff."""


@admin.register(EquityShare)
class EquityShareAdmin(RoleProtectedFinanceAdmin):
    list_display = ("organization", "member", "percentage", "effective_from", "effective_to")
    list_filter = ("organization", "effective_from")
    search_fields = ("member__user__username", "member__user__display_name", "agreement_reference")
    readonly_fields = ("public_id", "created_at", "recorded_by")
    autocomplete_fields = ("organization", "member")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(ProfitShareRule)
class ProfitShareRuleAdmin(RoleProtectedFinanceAdmin):
    list_display = ("organization", "member", "scope", "project_code", "percentage", "effective_from")
    list_filter = ("organization", "scope", "effective_from")
    search_fields = ("member__user__username", "project_code", "agreement_reference")
    readonly_fields = ("public_id", "created_at", "recorded_by")
    autocomplete_fields = ("organization", "member")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Compensation)
class CompensationAdmin(RoleProtectedFinanceAdmin):
    list_display = ("organization", "member", "pay_type", "amount", "currency", "effective_from", "effective_to")
    list_filter = ("organization", "pay_type", "currency")
    search_fields = ("member__user__username", "agreement_reference")
    readonly_fields = ("created_at", "recorded_by")
    autocomplete_fields = ("organization", "member")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(InternalServiceUsage)
class InternalServiceUsageAdmin(RoleProtectedFinanceAdmin):
    list_display = ("organization", "beneficiary", "service_code", "charge_type", "charged_amount", "status", "used_at")
    list_filter = ("organization", "service_code", "charge_type", "status")
    search_fields = ("beneficiary__username", "service_code", "reference")
    readonly_fields = ("public_id", "created_at", "recorded_by")
    autocomplete_fields = ("organization", "beneficiary")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(OrganizationFinancialEntry)
class OrganizationFinancialEntryAdmin(RoleProtectedFinanceAdmin):
    list_display = ("organization", "entry_type", "category", "amount", "currency", "occurred_on")
    list_filter = ("organization", "entry_type", "category", "currency")
    search_fields = ("description", "reference")
    readonly_fields = ("created_at", "recorded_by")
    autocomplete_fields = ("organization",)

    def save_model(self, request, obj, form, change):
        if not change:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(OrganizationAuditEvent)
class OrganizationAuditEventAdmin(RoleProtectedFinanceAdmin):
    list_display = ("organization", "actor", "action", "model_name", "created_at")
    list_filter = ("organization", "action", "model_name")
    search_fields = ("actor__username", "object_id", "summary")
    readonly_fields = tuple(field.name for field in OrganizationAuditEvent._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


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


@admin.register(DirectorInvestment)
class DirectorInvestmentAdmin(SuperuserOnlyReadOnlyAdmin):
    list_display = ("investor", "idea", "amount", "currency", "status", "created_at")
    list_filter = ("status", "currency", "created_at")
    search_fields = ("investor__user__username", "idea__title")
    readonly_fields = tuple(field.name for field in DirectorInvestment._meta.fields)


@admin.register(ShareTransferRequest)
class ShareTransferRequestAdmin(SuperuserOnlyReadOnlyAdmin):
    list_display = ("requester", "recipient", "percentage", "status", "created_at", "reviewed_by")
    list_filter = ("status", "created_at")
    search_fields = ("requester__user__username", "recipient__username")
    readonly_fields = tuple(field.name for field in ShareTransferRequest._meta.fields)


@admin.register(OrganizationRequest)
class OrganizationRequestAdmin(SuperuserOnlyReadOnlyAdmin):
    list_display = ("requester", "request_type", "subject", "status", "created_at", "reviewed_by")
    list_filter = ("request_type", "status", "created_at")
    search_fields = ("requester__user__username", "subject")
    readonly_fields = tuple(field.name for field in OrganizationRequest._meta.fields)
