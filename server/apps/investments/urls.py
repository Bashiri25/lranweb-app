from django.urls import path
from .views import (
    InvestmentProposalListCreateView,
    InvestmentProposalDetailView,
    InvestmentCampaignView,
    InvestmentProposalSubmitView,
    InvestmentProposalTransitionView,
    EquityHolderListView,
    EquityChangeCreateView,\n    InvestmentProposalEventListView,
)

urlpatterns = [
    path("campaigns/<uuid:public_id>/", InvestmentCampaignView.as_view(), name="investment-campaign"),
    path("proposals/<uuid:public_id>/events/", InvestmentProposalEventListView.as_view(), name="investment-proposal-events"),\n    path("proposals/<uuid:public_id>/transition/", InvestmentProposalTransitionView.as_view(), name="investment-proposal-transition"),
    path("proposals/<uuid:public_id>/submit/", InvestmentProposalSubmitView.as_view(), name="investment-proposal-submit"),
    path("proposals/", InvestmentProposalListCreateView.as_view(), name="investment-proposals"),
    path("proposals/<uuid:public_id>/", InvestmentProposalDetailView.as_view(), name="investment-proposal-detail"),
    path("equity/holders/", EquityHolderListView.as_view(), name="equity-holders"),
    path("equity/changes/", EquityChangeCreateView.as_view(), name="equity-changes"),
]
