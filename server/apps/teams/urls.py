from django.urls import path
from .views import TeamListCreateView, TeamDetailView, TeamInvitationListCreateView, InvitationRespondView, TeamRequestListCreateView, TeamRequestReviewView

urlpatterns = [
    path("", TeamListCreateView.as_view(), name="team-list-create"),
    path("<uuid:public_id>/", TeamDetailView.as_view(), name="team-detail"),
    path("<uuid:team_id>/invitations/", TeamInvitationListCreateView.as_view(), name="team-invitations"),
    path("invitations/<uuid:public_id>/respond/", InvitationRespondView.as_view(), name="invitation-respond"),
    path("<uuid:team_id>/requests/", TeamRequestListCreateView.as_view(), name="team-requests"),
    path("requests/<uuid:public_id>/review/", TeamRequestReviewView.as_view(), name="team-request-review"),
]
