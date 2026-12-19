from datetime import date

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count, Sum
from django.shortcuts import render
from django.utils import timezone

from .models import (
    Organization, OrganizationMember, EquityShare, ProfitShareRule,
    InternalServiceUsage, OrganizationFinancialEntry, OrganizationAuditEvent,
)


@staff_member_required
@user_passes_test(lambda user: user.is_superuser)
def organization_dashboard(request):
    today = timezone.localdate()
    month_start = today.replace(day=1)
    organization = Organization.objects.filter(is_active=True).order_by("id").first()
    context = {"organization": organization, "today": today, "dashboard_ready": bool(organization)}
    if organization:
        members = OrganizationMember.objects.filter(organization=organization)
        current_equity = EquityShare.objects.filter(
            organization=organization,
            effective_from__lte=today,
        ).filter(
            models_q_end_date(today)
        )
        current_profit_rules = ProfitShareRule.objects.filter(
            organization=organization,
            effective_from__lte=today,
        ).filter(models_q_end_date(today))
        month_entries = OrganizationFinancialEntry.objects.filter(
            organization=organization, occurred_on__gte=month_start, occurred_on__lte=today
        )
        month_usage = InternalServiceUsage.objects.filter(
            organization=organization, used_at__date__gte=month_start, used_at__date__lte=today
        ).exclude(status=InternalServiceUsage.Status.CANCELLED)
        context.update({
            "member_count": members.count(),
            "active_member_count": members.filter(status=OrganizationMember.Status.ACTIVE).count(),
            "members_by_type": members.values("member_type").annotate(total=Count("id")).order_by("member_type"),
            "equity_shares": current_equity.select_related("member__user").order_by("-percentage"),
            "equity_total": current_equity.aggregate(total=Sum("percentage"))["total"] or 0,
            "profit_rules": current_profit_rules.select_related("member__user").order_by("scope", "project_code"),
            "month_income": month_entries.filter(entry_type=OrganizationFinancialEntry.EntryType.INCOME).aggregate(total=Sum("amount"))["total"] or 0,
            "month_expenses": month_entries.filter(entry_type=OrganizationFinancialEntry.EntryType.EXPENSE).aggregate(total=Sum("amount"))["total"] or 0,
            "internal_usage_count": month_usage.count(),
            "internal_usage_cost": month_usage.aggregate(total=Sum("internal_cost"))["total"] or 0,
            "recent_usage": month_usage.select_related("beneficiary").order_by("-used_at")[:8],
            "recent_audit": OrganizationAuditEvent.objects.filter(organization=organization).select_related("actor")[:10],
        })
    return render(request, "admin/organization/dashboard.html", context)


def models_q_end_date(day):
    from django.db.models import Q
    return Q(effective_to__isnull=True) | Q(effective_to__gte=day)
