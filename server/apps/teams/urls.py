from django.urls import path
from .views import TeamListCreateView, TeamDetailView, TeamInvitationListCreateView, InvitationRespondView

urlpatterns = [
    path("", TeamListCreateView.as_view(), name="team-list-create"),
    path("<uuid:public_id>/", TeamDetailView.as_view(), name="team-detail"),
    path("<uuid:team_id>/invitations/", TeamInvitationListCreateView.as_view(), name="team-invitations"),
    path("invitations/<uuid:public_id>/respond/", InvitationRespondView.as_view(), name="invitation-respond"),
]
