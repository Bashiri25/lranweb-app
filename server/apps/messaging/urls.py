from django.urls import path
from .views import UserSearchView, ConversationListCreateView, MessageListCreateView, MessageDetailView, ConversationReadView, SyncCityCommunityView, CommunityGroupListView, CreateCommunityGroupView, JoinCommunityGroupView, PersonalizedCommunitySuggestionsView, InvestmentConversationView, TeamConversationView, ServiceRequestConversationView, CommunityGroupInvitationListCreateView, CommunityGroupInvitationRespondView, CommunityGroupJoinRequestListCreateView, CommunityGroupJoinRequestRespondView, MyCommunityGroupInvitationsView, CommunityGroupMemberManagementView, CancelCommunityGroupInvitationView

urlpatterns = [
    path("users/search/", UserSearchView.as_view(), name="messaging-user-search"),
    path("community/suggestions/", PersonalizedCommunitySuggestionsView.as_view(), name="community-suggestions"),
    path("community/groups/create/", CreateCommunityGroupView.as_view(), name="community-group-create"),
    path("community/groups/<uuid:public_id>/join/", JoinCommunityGroupView.as_view(), name="community-group-join"),
    path("community/groups/<uuid:public_id>/invitations/", CommunityGroupInvitationListCreateView.as_view(), name="community-group-invitations"),
    path("community/invitations/mine/", MyCommunityGroupInvitationsView.as_view(), name="community-group-my-invitations"),
    path("community/invitations/<uuid:public_id>/respond/", CommunityGroupInvitationRespondView.as_view(), name="community-group-invitation-respond"),
    path("community/invitations/<uuid:public_id>/cancel/", CancelCommunityGroupInvitationView.as_view(), name="community-group-invitation-cancel"),
    path("community/groups/<uuid:public_id>/members/<str:action>/", CommunityGroupMemberManagementView.as_view(), name="community-group-member-management"),
    path("community/groups/<uuid:public_id>/join-requests/", CommunityGroupJoinRequestListCreateView.as_view(), name="community-group-join-requests"),
    path("community/join-requests/<uuid:public_id>/respond/", CommunityGroupJoinRequestRespondView.as_view(), name="community-group-join-request-respond"),
    path("conversations/team/<uuid:team_id>/", TeamConversationView.as_view(), name="team-conversation"),
    path("conversations/service-request/<uuid:request_id>/", ServiceRequestConversationView.as_view(), name="service-request-conversation"),
    path("conversations/investment/<uuid:proposal_id>/", InvestmentConversationView.as_view(), name="investment-conversation"),
    path("community/groups/", CommunityGroupListView.as_view(), name="community-group-list"),
    path("community/city/sync/", SyncCityCommunityView.as_view(), name="community-city-sync"),
    path("conversations/", ConversationListCreateView.as_view(), name="conversation-list-create"),
    path("conversations/<uuid:public_id>/messages/", MessageListCreateView.as_view(), name="message-list-create"),
    path("conversations/<uuid:public_id>/read/", ConversationReadView.as_view(), name="conversation-read"),
    path("messages/<uuid:public_id>/", MessageDetailView.as_view(), name="message-detail"),
]
