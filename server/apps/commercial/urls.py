from django.urls import path
from .views import (PlatformManagerMeView, CommissionRuleListCreateView,
                    SubscriptionPlanListCreateView, DiscountCodeListCreateView,
                    DiscountCodeDetailView, CommercialAuditListView, CommissionChargeLedgerView)

urlpatterns = [
    path("managers/me/", PlatformManagerMeView.as_view(), name="platform-manager-me"),
    path("commissions/", CommissionRuleListCreateView.as_view(), name="commission-rules"),
    path("commission-ledger/", CommissionChargeLedgerView.as_view(), name="commission-charge-ledger"),
    path("subscription-plans/", SubscriptionPlanListCreateView.as_view(), name="subscription-plans"),
    path("discount-codes/", DiscountCodeListCreateView.as_view(), name="discount-codes"),
    path("discount-codes/<uuid:public_id>/", DiscountCodeDetailView.as_view(), name="discount-code-detail"),
    path("audit/", CommercialAuditListView.as_view(), name="commercial-audit"),
]
