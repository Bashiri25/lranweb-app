from django.urls import path
from .views import TeamListCreateView, TeamDetailView, TeamInvitationListCreateView, InvitationRespondView, TeamMemberListView, TeamMemberRoleView, TeamMemberRemoveView, TeamLeaveView, TeamOwnershipTransferView

urlpatterns = [
    path("", TeamListCreateView.as_view(), name="team-list-create"),
    path("<uuid:public_id>/", TeamDetailView.as_view(), name="team-detail"),
    path("<uuid:public_id>/members/", TeamMemberListView.as_view(), name="team-members"),
    path("<uuid:public_id>/members/<uuid:user_id>/role/", TeamMemberRoleView.as_view(), name="team-member-role"),
    path("<uuid:public_id>/members/<uuid:user_id>/", TeamMemberRemoveView.as_view(), name="team-member-remove"),
    path("<uuid:public_id>/leave/", TeamLeaveView.as_view(), name="team-leave"),
    path("<uuid:public_id>/transfer-ownership/", TeamOwnershipTransferView.as_view(), name="team-transfer-ownership"),
    path("<uuid:team_id>/invitations/", TeamInvitationListCreateView.as_view(), name="team-invitations"),
    path("invitations/<uuid:public_id>/respond/", InvitationRespondView.as_view(), name="invitation-respond"),
]
