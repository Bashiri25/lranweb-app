from django.urls import path
from .views import (
    SupportTicketListCreateView, SupportTicketDetailView, SupportTicketReplyView,
    SupportTicketManageView, ConversationReportCreateView, ModerationEvidenceView,
)

urlpatterns = [
    path("tickets/", SupportTicketListCreateView.as_view(), name="support-tickets"),
    path("reports/conversations/", ConversationReportCreateView.as_view(), name="conversation-report-create"),
    path("tickets/<uuid:public_id>/", SupportTicketDetailView.as_view(), name="support-ticket-detail"),
    path("tickets/<uuid:public_id>/reply/", SupportTicketReplyView.as_view(), name="support-ticket-reply"),
    path("tickets/<uuid:public_id>/manage/", SupportTicketManageView.as_view(), name="support-ticket-manage"),
    path("tickets/<uuid:public_id>/evidence/", ModerationEvidenceView.as_view(), name="moderation-evidence"),
]
