from django.urls import path
from .views import MessageReactionView, CommunityGroupInviteCreateView, CommunityGroupInviteRevokeView, JoinCommunityGroupInviteView, TransferCommunityGroupOwnershipView, MessageReportModerationView, MessageReportCreateView, ConversationListCreateView, MessageListCreateView, MessageDetailView, ConversationReadView, SyncCityCommunityView, CommunityGroupListView, CreateCommunityGroupView, JoinCommunityGroupView, PersonalizedCommunitySuggestionsView, CommunityGroupMemberRoleView, CommunityGroupMemberRemoveView, LeaveCommunityGroupView, InvestmentConversationView, TeamConversationView, ServiceRequestConversationView

urlpatterns = [
    path("community/suggestions/", PersonalizedCommunitySuggestionsView.as_view(), name="community-suggestions"),
    path("community/groups/create/", CreateCommunityGroupView.as_view(), name="community-group-create"),
    path("community/groups/<uuid:public_id>/join/", JoinCommunityGroupView.as_view(), name="community-group-join"),
    path("community/groups/<uuid:public_id>/leave/", LeaveCommunityGroupView.as_view(), name="community-group-leave"),
    path("community/groups/<uuid:public_id>/transfer-ownership/", TransferCommunityGroupOwnershipView.as_view(), name="community-group-transfer-ownership"),
    path("community/groups/<uuid:public_id>/invites/", CommunityGroupInviteCreateView.as_view(), name="community-group-invite-create"),
    path("community/groups/<uuid:public_id>/invites/<int:invite_id>/revoke/", CommunityGroupInviteRevokeView.as_view(), name="community-group-invite-revoke"),
    path("community/invites/join/", JoinCommunityGroupInviteView.as_view(), name="community-group-invite-join"),
    path("community/groups/<uuid:public_id>/members/<uuid:user_id>/role/", CommunityGroupMemberRoleView.as_view(), name="community-group-member-role"),
    path("community/groups/<uuid:public_id>/members/<uuid:user_id>/", CommunityGroupMemberRemoveView.as_view(), name="community-group-member-remove"),
    path("conversations/team/<uuid:team_id>/", TeamConversationView.as_view(), name="team-conversation"),
    path("conversations/service-request/<uuid:request_id>/", ServiceRequestConversationView.as_view(), name="service-request-conversation"),
    path("conversations/investment/<uuid:proposal_id>/", InvestmentConversationView.as_view(), name="investment-conversation"),
    path("community/groups/", CommunityGroupListView.as_view(), name="community-group-list"),
    path("community/city/sync/", SyncCityCommunityView.as_view(), name="community-city-sync"),
    path("conversations/", ConversationListCreateView.as_view(), name="conversation-list-create"),
    path("conversations/<uuid:public_id>/messages/", MessageListCreateView.as_view(), name="message-list-create"),
    path("conversations/<uuid:public_id>/read/", ConversationReadView.as_view(), name="conversation-read"),
    path("messages/<uuid:public_id>/", MessageDetailView.as_view(), name="message-detail"),
    path("messages/<uuid:public_id>/report/", MessageReportCreateView.as_view(), name="message-report"),
    path("messages/<uuid:public_id>/reactions/", MessageReactionView.as_view(), name="message-reactions"),
    path("moderation/message-reports/", MessageReportModerationView.as_view(), name="message-report-list"),
    path("moderation/message-reports/<int:report_id>/", MessageReportModerationView.as_view(), name="message-report-review"),
]
