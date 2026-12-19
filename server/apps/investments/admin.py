from django.contrib import admin
from .models import InvestmentProposal, InvestmentCampaign, EquityHolder, EquityChange, InvestmentProposalEvent


class SuperuserReadOnlyAdmin(admin.ModelAdmin):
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


class InvestmentProposalReadOnlyAdmin(admin.ModelAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser or request.user.has_perm("investments.view_investmentproposal")

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.has_perm("investments.view_investmentproposal")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(InvestmentProposal)
class InvestmentProposalAdmin(InvestmentProposalReadOnlyAdmin):
    list_display = ("public_id", "idea", "proposer", "amount", "currency", "equity_percent", "status", "created_at")
    list_filter = ("status", "currency", "created_at")
    search_fields = ("idea__title", "proposer__username", "public_id")
    readonly_fields = tuple(field.name for field in InvestmentProposal._meta.fields)


@admin.register(InvestmentCampaign)
class InvestmentCampaignAdmin(admin.ModelAdmin):
    list_display = ("idea", "target_amount", "minimum_contribution", "maximum_contribution", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("idea__title",)
    readonly_fields = ("created_at", "updated_at")
    autocomplete_fields = ("idea",)

    def get_queryset(self, request):
        queryset = super().get_queryset(request).select_related("idea")
        if request.user.is_superuser:
            return queryset
        return queryset.filter(idea__visibility="public", idea__status="published")


@admin.register(EquityHolder)
class EquityHolderAdmin(SuperuserReadOnlyAdmin):
    list_display = ("idea", "holder", "shares", "share_class", "recorded_by", "recorded_at")
    list_filter = ("share_class", "recorded_at")
    search_fields = ("idea__title", "holder__username", "recorded_by__username")
    readonly_fields = tuple(field.name for field in EquityHolder._meta.fields)


@admin.register(EquityChange)
class EquityChangeAdmin(SuperuserReadOnlyAdmin):
    list_display = ("idea", "holder", "change_amount", "actor", "reason", "created_at")
    list_filter = ("created_at",)
    search_fields = ("idea__title", "holder__username", "actor__username", "reason")
    readonly_fields = tuple(field.name for field in EquityChange._meta.fields)


@admin.register(InvestmentProposalEvent)
class InvestmentProposalEventAdmin(InvestmentProposalReadOnlyAdmin):
    list_display = ("proposal", "actor", "from_status", "to_status", "created_at")
    list_filter = ("from_status", "to_status", "created_at")
    search_fields = ("proposal__public_id", "actor__username")
    readonly_fields = tuple(field.name for field in InvestmentProposalEvent._meta.fields)
