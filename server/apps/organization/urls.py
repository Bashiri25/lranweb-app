from django.urls import path
from .api import (
    OrganizationProfileView, DirectorInvestmentListCreateView,
    ShareTransferListCreateView, ShareTransferReviewView,
    OrganizationRequestListCreateView, OrganizationRequestReviewView,
)

urlpatterns = [
    path("me/", OrganizationProfileView.as_view(), name="organization-me"),
    path("personal-investments/", DirectorInvestmentListCreateView.as_view(), name="director-personal-investments"),
    path("share-transfers/", ShareTransferListCreateView.as_view(), name="share-transfer-list-create"),
    path("share-transfers/<uuid:public_id>/review/", ShareTransferReviewView.as_view(), name="share-transfer-review"),
    path("requests/", OrganizationRequestListCreateView.as_view(), name="organization-request-list-create"),
    path("requests/<uuid:public_id>/review/", OrganizationRequestReviewView.as_view(), name="organization-request-review"),
]
