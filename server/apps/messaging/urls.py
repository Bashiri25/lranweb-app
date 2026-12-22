from django.urls import path
from .views import ConversationListCreateView, MessageListCreateView, MessageDetailView, MessageEditHistoryView, ConversationReadView, SyncCityCommunityView, CommunityGroupListView, CreateCommunityGroupView, JoinCommunityGroupView, PersonalizedCommunitySuggestionsView, CommunityGroupHistorySettingsView, CommunityGroupManagersView, CommunityGroupMembersView, CommunityGroupJoinRequestsView, CommunityGroupModerationView, InvestmentConversationView, TeamConversationView, ServiceRequestConversationView

urlpatterns = [
    path("community/suggestions/", PersonalizedCommunitySuggestionsView.as_view(), name="community-suggestions"),
    path("community/groups/create/", CreateCommunityGroupView.as_view(), name="community-group-create"),
    path("community/groups/<uuid:public_id>/join/", JoinCommunityGroupView.as_view(), name="community-group-join"),
    path("community/groups/<uuid:public_id>/history-settings/", CommunityGroupHistorySettingsView.as_view(), name="community-group-history-settings"),
    path("community/groups/<uuid:public_id>/members/", CommunityGroupMembersView.as_view(), name="community-group-members"),
    path("community/groups/<uuid:public_id>/join-requests/", CommunityGroupJoinRequestsView.as_view(), name="community-group-join-requests"),
    path("community/groups/<uuid:public_id>/moderation/", CommunityGroupModerationView.as_view(), name="community-group-moderation"),
    path("community/groups/<uuid:public_id>/join-requests/<uuid:request_public_id>/decision/", CommunityGroupJoinRequestsView.as_view(), name="community-group-join-request-decision"),
    path("community/groups/<uuid:public_id>/managers/", CommunityGroupManagersView.as_view(), name="community-group-managers"),
    path("community/groups/<uuid:public_id>/managers/<uuid:user_public_id>/", CommunityGroupManagersView.as_view(), name="community-group-manager-detail"),
    path("conversations/team/<uuid:team_id>/", TeamConversationView.as_view(), name="team-conversation"),
    path("conversations/service-request/<uuid:request_id>/", ServiceRequestConversationView.as_view(), name="service-request-conversation"),
    path("conversations/investment/<uuid:proposal_id>/", InvestmentConversationView.as_view(), name="investment-conversation"),
    path("community/groups/", CommunityGroupListView.as_view(), name="community-group-list"),
    path("community/city/sync/", SyncCityCommunityView.as_view(), name="community-city-sync"),
    path("conversations/", ConversationListCreateView.as_view(), name="conversation-list-create"),
    path("conversations/<uuid:public_id>/messages/", MessageListCreateView.as_view(), name="message-list-create"),
    path("conversations/<uuid:public_id>/read/", ConversationReadView.as_view(), name="conversation-read"),
    path("messages/<uuid:public_id>/", MessageDetailView.as_view(), name="message-detail"),
    path("messages/<uuid:public_id>/edit-history/", MessageEditHistoryView.as_view(), name="message-edit-history"),
]
