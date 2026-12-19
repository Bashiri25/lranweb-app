from django.urls import path
from .views import MessageAttachmentListCreateView, MessageAttachmentDownloadView, MessageAttachmentDeleteView, ConversationListCreateView, MessageListCreateView, MessageDetailView, ConversationReadView, SyncCityCommunityView, CommunityGroupListView, CreateCommunityGroupView, JoinCommunityGroupView, PersonalizedCommunitySuggestionsView, InvestmentConversationView, TeamConversationView, ServiceRequestConversationView

urlpatterns = [
    path("conversations/<uuid:conversation_id>/messages/<uuid:message_id>/attachments/", MessageAttachmentListCreateView.as_view(), name="message-attachment-list-create"),
    path("attachments/<uuid:public_id>/download/", MessageAttachmentDownloadView.as_view(), name="message-attachment-download"),
    path("attachments/<uuid:public_id>/", MessageAttachmentDeleteView.as_view(), name="message-attachment-delete"),
    path("community/suggestions/", PersonalizedCommunitySuggestionsView.as_view(), name="community-suggestions"),
    path("community/groups/create/", CreateCommunityGroupView.as_view(), name="community-group-create"),
    path("community/groups/<uuid:public_id>/join/", JoinCommunityGroupView.as_view(), name="community-group-join"),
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
