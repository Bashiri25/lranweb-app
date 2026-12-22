from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Sum, Q
from django.shortcuts import render
from django.utils import timezone

from .models import (
    Organization, OrganizationMember, EquityShare, ProfitShareRule,
    InternalServiceUsage, OrganizationFinancialEntry, OrganizationAuditEvent,
    OrganizationRequest, ShareTransferRequest, DirectorInvestment,
)
from django.contrib.auth import get_user_model
from apps.ideas.models import Idea, IdeaStatus
from apps.teams.models import Team
from apps.experts.models import ExpertProfile, ServiceListing
from apps.marketplace.models import Product, Order
from apps.investments.models import InvestmentProposal
from apps.messaging.models import CommunityGroup
from apps.marketplace.platform_controls import is_platform_admin_user

User = get_user_model()


@login_required
def organization_dashboard(request):
    director_membership = OrganizationMember.objects.filter(
        user=request.user, status=OrganizationMember.Status.ACTIVE,
        organization__is_active=True, is_director=True,
    ).select_related("organization").first()
    platform_admin = is_platform_admin_user(request.user)
    if not (
        request.user.is_superuser
        or request.user.has_perm("organization.view_organization")
        or director_membership
        or platform_admin
    ):
        raise PermissionDenied
    today = timezone.localdate()
    month_start = today.replace(day=1)
    organization = director_membership.organization if director_membership else Organization.objects.filter(is_active=True).order_by("id").first()
    can_view_finance = (
        request.user.is_superuser
        or request.user.has_perm("organization.view_equityshare")
        or bool(director_membership)
        or platform_admin
    )
    context = {
        "organization": organization,
        "today": today,
        "dashboard_ready": bool(organization),
        "can_view_finance": can_view_finance,
    }
    if request.user.is_superuser or platform_admin:
        context["platform_metrics"] = {
            "users": User.objects.count(),
            "active_users": User.objects.filter(is_active=True).count(),
            "public_ideas": Idea.objects.filter(status=IdeaStatus.PUBLISHED, visibility="public").count(),
            "open_teams": Team.objects.filter(is_open=True, idea__status=IdeaStatus.PUBLISHED, idea__visibility="public").count(),
            "available_experts": ExpertProfile.objects.filter(is_available=True, user__is_active=True).count(),
            "active_services": ServiceListing.objects.filter(status=ServiceListing.Status.ACTIVE).count(),
            "active_products": Product.objects.filter(status=Product.Status.ACTIVE, seller__is_active=True, stock_quantity__gt=0).count(),
            "pending_orders": Order.objects.filter(status=Order.Status.PENDING).count(),
            "proposals_under_review": InvestmentProposal.objects.filter(status__in=[
                InvestmentProposal.Status.SUBMITTED, InvestmentProposal.Status.UNDER_REVIEW,
            ]).count(),
            "active_public_groups": CommunityGroup.objects.filter(is_active=True).count(),
        }
    if organization:
        members = OrganizationMember.objects.filter(organization=organization)
        current_member = members.filter(user=request.user, status=OrganizationMember.Status.ACTIVE).first()
        if current_member and current_member.is_director:
            pending_requests = OrganizationRequest.objects.filter(
                organization=organization, status=OrganizationRequest.Status.PENDING
            ).select_related("requester__user").order_by("created_at")[:20]
            pending_transfers = ShareTransferRequest.objects.filter(
                organization=organization, status=ShareTransferRequest.Status.PENDING
            ).select_related("requester__user", "recipient").order_by("created_at")[:20]
            context.update({
                "is_director": True,
                "pending_requests": pending_requests,
                "pending_requests_count": OrganizationRequest.objects.filter(
                    organization=organization, status=OrganizationRequest.Status.PENDING
                ).count(),
                "pending_transfers": pending_transfers,
                "pending_transfers_count": ShareTransferRequest.objects.filter(
                    organization=organization, status=ShareTransferRequest.Status.PENDING
                ).count(),
                "personal_investment_count": DirectorInvestment.objects.filter(
                    organization=organization, investor=current_member
                ).count(),
            })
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
