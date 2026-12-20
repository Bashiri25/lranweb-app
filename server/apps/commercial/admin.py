from django.contrib import admin
from .models import (PlatformManagerAccount, CommissionRule, SubscriptionPlan,
                     DiscountCode, DiscountRedemption, CommercialAuditLog, CommissionCharge,
                     ManagerDecision, ManagerDecisionVote, ManagerEquityTransferRequest, ManagerEquityOpeningProposal, EquityHolder, EquityLedgerEntry, FinancialAccount, FinancialTransaction, FinancialLedgerEntry, ManagerCommissionAllocation, ManagerCommissionPayoutRequest, EmployeeSalaryExpense, EquityHolderCommissionAllocation, EmployeeSalaryExpenseAllocation)


@admin.register(PlatformManagerAccount)
class PlatformManagerAccountAdmin(admin.ModelAdmin):
    list_display = ("slot", "user", "is_active", "voting_weight", "equity_percent", "created_at")
    list_filter = ("slot", "is_active")
    readonly_fields = tuple(field.name for field in PlatformManagerAccount._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CommissionRule)
class CommissionRuleAdmin(admin.ModelAdmin):
    list_display = ("scope", "category", "rate_percent", "effective_at", "created_by")
    list_filter = ("scope", "effective_at")
    readonly_fields = ("public_id", "created_by", "created_at")
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "amount", "currency", "billing_period_days", "effective_at", "is_active")
    readonly_fields = tuple(field.name for field in SubscriptionPlan._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(DiscountCode)
class DiscountCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "scope", "discount_type", "value", "is_active", "expires_at")
    readonly_fields = tuple(field.name for field in DiscountCode._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(DiscountRedemption)
class DiscountRedemptionAdmin(admin.ModelAdmin):
    list_display = ("discount_code", "user", "target_type", "original_amount", "discount_amount", "created_at")
    readonly_fields = tuple(field.name for field in DiscountRedemption._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(CommercialAuditLog)
class CommercialAuditLogAdmin(admin.ModelAdmin):
    list_display = ("actor", "action", "entity_type", "entity_id", "created_at")
    readonly_fields = tuple(field.name for field in CommercialAuditLog._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False



@admin.register(CommissionCharge)
class CommissionChargeAdmin(admin.ModelAdmin):
    list_display = ("scope", "category", "target_type", "target_reference", "base_amount", "rate_percent", "commission_amount", "currency", "allocation_status", "allocation_attempted_at", "assessed_at")
    list_filter = ("scope", "category", "currency", "allocation_status", "assessed_at")
    search_fields = ("target_type", "target_reference", "allocation_error")
    readonly_fields = tuple(field.name for field in CommissionCharge._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(ManagerDecision)
class ManagerDecisionAdmin(admin.ModelAdmin):
    list_display = ("title", "scope", "approval_mode", "status", "closes_at", "created_by")
    list_filter = ("scope", "approval_mode", "status")
    search_fields = ("title", "description")
    readonly_fields = tuple(field.name for field in ManagerDecision._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(ManagerDecisionVote)
class ManagerDecisionVoteAdmin(admin.ModelAdmin):
    list_display = ("decision", "manager", "choice", "weight_snapshot", "cast_at")
    list_filter = ("choice", "cast_at")
    readonly_fields = tuple(field.name for field in ManagerDecisionVote._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(ManagerEquityTransferRequest)
class ManagerEquityTransferRequestAdmin(admin.ModelAdmin):
    list_display = ("recipient_name", "from_manager", "recipient_manager", "equity_percent", "transfer_kind", "consideration_amount", "status", "reviewed_by", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("recipient_name", "recipient_identifier")
    readonly_fields = tuple(field.name for field in ManagerEquityTransferRequest._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(EquityHolder)
class EquityHolderAdmin(admin.ModelAdmin):
    list_display = ("name", "identifier", "equity_percent", "updated_at")
    search_fields = ("name", "identifier")
    readonly_fields = tuple(field.name for field in EquityHolder._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(EquityLedgerEntry)
class EquityLedgerEntryAdmin(admin.ModelAdmin):
    list_display = ("holder", "manager", "entry_type", "amount_percent", "balance_before", "balance_after", "source_manager", "created_at")
    list_filter = ("entry_type", "created_at")
    search_fields = ("holder__name", "holder__identifier")
    readonly_fields = tuple(field.name for field in EquityLedgerEntry._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False



@admin.register(FinancialAccount)
class FinancialAccountAdmin(admin.ModelAdmin):
    list_display = ("title", "code", "currency", "balance", "is_active", "updated_at")
    list_filter = ("currency", "is_active")
    search_fields = ("title", "code")
    readonly_fields = tuple(field.name for field in FinancialAccount._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(FinancialTransaction)
class FinancialTransactionAdmin(admin.ModelAdmin):
    list_display = ("public_id", "account", "direction", "purpose", "amount", "status", "initiated_by", "reviewed_by", "created_at")
    list_filter = ("direction", "purpose", "status", "created_at")
    search_fields = ("description", "external_reference")
    readonly_fields = tuple(field.name for field in FinancialTransaction._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(FinancialLedgerEntry)
class FinancialLedgerEntryAdmin(admin.ModelAdmin):
    list_display = ("account", "direction", "amount", "balance_before", "balance_after", "actor", "created_at")
    list_filter = ("direction", "created_at")
    readonly_fields = tuple(field.name for field in FinancialLedgerEntry._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False



@admin.register(ManagerEquityOpeningProposal)
class ManagerEquityOpeningProposalAdmin(admin.ModelAdmin):
    list_display = ("public_id", "proposed_by", "manager_one_percent", "manager_two_percent", "status", "reviewed_by", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("reason", "review_note")
    readonly_fields = tuple(field.name for field in ManagerEquityOpeningProposal._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(ManagerCommissionAllocation)
class ManagerCommissionAllocationAdmin(admin.ModelAdmin):
    list_display = ("commission_charge", "manager", "share_percent", "amount", "currency", "created_at")
    readonly_fields = tuple(field.name for field in ManagerCommissionAllocation._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(ManagerCommissionPayoutRequest)
class ManagerCommissionPayoutRequestAdmin(admin.ModelAdmin):
    list_display = ("public_id", "manager", "amount", "currency", "status", "created_at", "processed_at")
    list_filter = ("status", "currency", "created_at")
    exclude = ("destination_iban",)
    readonly_fields = tuple(field.name for field in ManagerCommissionPayoutRequest._meta.fields if field.name != "destination_iban")
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(EmployeeSalaryExpense)
class EmployeeSalaryExpenseAdmin(admin.ModelAdmin):
    list_display = ("employee_name", "amount", "currency", "salary_period_start", "salary_period_end", "status", "proposed_by", "reviewed_by")
    list_filter = ("status", "currency", "salary_period_start")
    search_fields = ("employee_name", "employee_reference", "payment_reference")
    readonly_fields = tuple(field.name for field in EmployeeSalaryExpense._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(EquityHolderCommissionAllocation)
class EquityHolderCommissionAllocationAdmin(admin.ModelAdmin):
    list_display = ("commission_charge", "holder", "share_percent", "amount", "currency", "created_at")
    readonly_fields = tuple(field.name for field in EquityHolderCommissionAllocation._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(EmployeeSalaryExpenseAllocation)
class EmployeeSalaryExpenseAllocationAdmin(admin.ModelAdmin):
    list_display = ("expense", "manager", "holder", "share_percent", "amount", "currency", "created_at")
    readonly_fields = tuple(field.name for field in EmployeeSalaryExpenseAllocation._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
