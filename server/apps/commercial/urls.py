from django.urls import path
from .views import (PlatformManagerMeView, CommissionRuleListCreateView,
                    SubscriptionPlanListCreateView, DiscountCodeListCreateView,
                    DiscountCodeDetailView, CommercialAuditListView, CommissionChargeLedgerView,
                    ManagerDecisionListCreateView, ManagerDecisionVoteView, ManagerDecisionFinalizeView,
                    ManagerEquityTransferRequestListCreateView, ManagerEquityTransferReviewView, ManagerEquityOpeningProposalListCreateView, ManagerEquityOpeningReviewView, EquityRegisterView, FinancialAccountListCreateView, FinancialTransactionListCreateView, FinancialTransactionReviewView, FinancialLedgerView, FinancialSummaryView)

urlpatterns = [
    path("managers/me/", PlatformManagerMeView.as_view(), name="platform-manager-me"),
    path("commissions/", CommissionRuleListCreateView.as_view(), name="commission-rules"),
    path("commission-ledger/", CommissionChargeLedgerView.as_view(), name="commission-charge-ledger"),
    path("subscription-plans/", SubscriptionPlanListCreateView.as_view(), name="subscription-plans"),
    path("discount-codes/", DiscountCodeListCreateView.as_view(), name="discount-codes"),
    path("discount-codes/<uuid:public_id>/", DiscountCodeDetailView.as_view(), name="discount-code-detail"),
    path("audit/", CommercialAuditListView.as_view(), name="commercial-audit"),
    path("manager-decisions/", ManagerDecisionListCreateView.as_view(), name="manager-decisions"),
    path("manager-decisions/<uuid:public_id>/vote/", ManagerDecisionVoteView.as_view(), name="manager-decision-vote"),
    path("manager-decisions/<uuid:public_id>/finalize/", ManagerDecisionFinalizeView.as_view(), name="manager-decision-finalize"),
    path("equity-register/", EquityRegisterView.as_view(), name="equity-register"),
    path("manager-equity-opening-proposals/", ManagerEquityOpeningProposalListCreateView.as_view(), name="manager-equity-opening-proposals"),
    path("manager-equity-opening-proposals/<uuid:public_id>/review/", ManagerEquityOpeningReviewView.as_view(), name="manager-equity-opening-review"),
    path("financial-accounts/", FinancialAccountListCreateView.as_view(), name="financial-accounts"),
    path("financial-transactions/", FinancialTransactionListCreateView.as_view(), name="financial-transactions"),
    path("financial-transactions/<uuid:public_id>/review/", FinancialTransactionReviewView.as_view(), name="financial-transaction-review"),
    path("financial-ledger/", FinancialLedgerView.as_view(), name="financial-ledger"),
    path("financial-summary/", FinancialSummaryView.as_view(), name="financial-summary"),
    path("manager-equity-transfers/", ManagerEquityTransferRequestListCreateView.as_view(), name="manager-equity-transfers"),
    path("manager-equity-transfers/<uuid:public_id>/review/", ManagerEquityTransferReviewView.as_view(), name="manager-equity-transfer-review"),
]
