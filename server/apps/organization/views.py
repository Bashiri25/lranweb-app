from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Sum, Q
from django.shortcuts import render
from django.utils import timezone

from .models import (
    Organization, OrganizationMember, EquityShare, ProfitShareRule,
    InternalServiceUsage, OrganizationFinancialEntry, OrganizationAuditEvent,
)


@staff_member_required
def organization_dashboard(request):
    if not (request.user.is_superuser or request.user.has_perm("organization.view_organization")):
        raise PermissionDenied
    today = timezone.localdate()
    month_start = today.replace(day=1)
    organization = Organization.objects.filter(is_active=True).order_by("id").first()
    can_view_finance = request.user.is_superuser or request.user.has_perm("organization.view_equityshare")
    context = {
        "organization": organization,
        "today": today,
        "dashboard_ready": bool(organization),
        "can_view_finance": can_view_finance,
    }
    if organization:
        members = OrganizationMember.objects.filter(organization=organization)
        context.update({
            "member_count": members.count(),
            "active_member_count": members.filter(status=OrganizationMember.Status.ACTIVE).count(),
        })
        if can_view_finance:
            current_equity = EquityShare.objects.filter(
                organization=organization, effective_from__lte=today,
            ).filter(Q(effective_to__isnull=True) | Q(effective_to__gte=today))
            current_profit_rules = ProfitShareRule.objects.filter(
                organization=organization, effective_from__lte=today,
            ).filter(Q(effective_to__isnull=True) | Q(effective_to__gte=today))
            month_entries = OrganizationFinancialEntry.objects.filter(
                organization=organization, occurred_on__gte=month_start, occurred_on__lte=today
            )
            month_usage = InternalServiceUsage.objects.filter(
                organization=organization, used_at__date__gte=month_start, used_at__date__lte=today
            ).exclude(status=InternalServiceUsage.Status.CANCELLED)
            context.update({
                "equity_shares": current_equity.select_related("member__user").order_by("-percentage"),
                "equity_total": current_equity.aggregate(total=Sum("percentage"))["total"] or 0,
                "profit_rules": current_profit_rules.select_related("member__user").order_by("scope", "project_code"),
                "month_income": month_entries.filter(entry_type=OrganizationFinancialEntry.EntryType.INCOME).aggregate(total=Sum("amount"))["total"] or 0,
                "month_expenses": month_entries.filter(entry_type=OrganizationFinancialEntry.EntryType.EXPENSE).aggregate(total=Sum("amount"))["total"] or 0,
                "internal_usage_count": month_usage.count(),
                "internal_usage_cost": month_usage.aggregate(total=Sum("internal_cost"))["total"],
                "recent_usage": month_usage.select_related("beneficiary").order_by("-used_at")[:8],
                "recent_audit": OrganizationAuditEvent.objects.filter(organization=organization).select_related("actor")[:10],
            })
    return render(request, "admin/organization/dashboard.html", context)
