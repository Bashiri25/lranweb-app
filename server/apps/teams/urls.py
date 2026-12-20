from django.urls import path
from .views import TeamListCreateView, TeamDetailView, TeamInvitationListCreateView, InvitationRespondView, TeamMemberRemoveView

urlpatterns = [
    path("", TeamListCreateView.as_view(), name="team-list-create"),
    path("<uuid:public_id>/", TeamDetailView.as_view(), name="team-detail"),
    path("<uuid:team_id>/invitations/", TeamInvitationListCreateView.as_view(), name="team-invitations"),
    path("<uuid:team_id>/members/<uuid:user_id>/", TeamMemberRemoveView.as_view(), name="team-member-remove"),
    path("invitations/<uuid:public_id>/respond/", InvitationRespondView.as_view(), name="invitation-respond"),
]
