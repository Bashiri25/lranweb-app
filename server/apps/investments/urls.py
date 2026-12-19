from django.urls import path
from .views import InvestmentProposalListCreateView, InvestmentProposalDetailView, EquityHolderListView, EquityChangeCreateView
urlpatterns = [
    path("proposals/", InvestmentProposalListCreateView.as_view(), name="investment-proposals"),
    path("proposals/<uuid:public_id>/", InvestmentProposalDetailView.as_view(), name="investment-proposal-detail"),
    path("equity/holders/", EquityHolderListView.as_view(), name="equity-holders"),
    path("equity/changes/", EquityChangeCreateView.as_view(), name="equity-changes"),
]
