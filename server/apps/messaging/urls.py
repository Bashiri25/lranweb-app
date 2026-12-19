from django.urls import path
from .views import ConversationListCreateView, MessageListCreateView, MessageDetailView, ConversationReadView, SyncCityCommunityView, CommunityGroupListView, InvestmentConversationView, TeamConversationView, ServiceRequestConversationView

urlpatterns = [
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
