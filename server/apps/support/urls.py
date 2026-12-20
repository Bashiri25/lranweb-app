from django.urls import path
from .views import (
    SupportTicketListCreateView, SupportTicketDetailView, SupportTicketReplyView,
    SupportTicketManageView, ConversationReportCreateView, ModerationCaseListView, ModerationEvidenceView,
    ModerationAppealListCreateView, ModerationAppealReviewView,
)

urlpatterns = [
    path("tickets/", SupportTicketListCreateView.as_view(), name="support-tickets"),
    path("reports/conversations/", ConversationReportCreateView.as_view(), name="conversation-report-create"),
    path("moderation/cases/", ModerationCaseListView.as_view(), name="moderation-case-list"),
    path("moderation/appeals/", ModerationAppealListCreateView.as_view(), name="moderation-appeal-list-create"),
    path("moderation/appeals/<uuid:public_id>/review/", ModerationAppealReviewView.as_view(), name="moderation-appeal-review"),
    path("tickets/<uuid:public_id>/", SupportTicketDetailView.as_view(), name="support-ticket-detail"),
    path("tickets/<uuid:public_id>/reply/", SupportTicketReplyView.as_view(), name="support-ticket-reply"),
    path("tickets/<uuid:public_id>/manage/", SupportTicketManageView.as_view(), name="support-ticket-manage"),
    path("tickets/<uuid:public_id>/evidence/", ModerationEvidenceView.as_view(), name="moderation-evidence"),
]
