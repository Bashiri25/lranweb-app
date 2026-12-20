from django.urls import path
from .views import (
    SupportTicketListCreateView, SupportTicketDetailView, SupportTicketReplyView,
    SupportTicketManageView, ConversationReportCreateView, ModerationCaseListView, ModerationEvidenceView,
    ModerationAppealListCreateView, ModerationAppealReviewView,
    ModerationStaffAccessView, ModerationStaffAccessDetailView,
    AccountSanctionListCreateView, AccountSanctionReviewView,
    AccountSanctionAppealListCreateView, AccountSanctionAppealReviewView,
    AccountUserReportCreateView, MyAccountUserReportsView,
    AccountUserReportModerationQueueView, AccountUserReportReviewView,
)

urlpatterns = [
    path("tickets/", SupportTicketListCreateView.as_view(), name="support-tickets"),
    path("reports/conversations/", ConversationReportCreateView.as_view(), name="conversation-report-create"),
    path("reports/users/", AccountUserReportCreateView.as_view(), name="account-user-report-create"),
    path("reports/users/mine/", MyAccountUserReportsView.as_view(), name="account-user-report-mine"),
    path("moderation/user-reports/", AccountUserReportModerationQueueView.as_view(), name="account-user-report-queue"),
    path("moderation/user-reports/<uuid:public_id>/review/", AccountUserReportReviewView.as_view(), name="account-user-report-review"),
    path("moderation/cases/", ModerationCaseListView.as_view(), name="moderation-case-list"),
    path("moderation/appeals/", ModerationAppealListCreateView.as_view(), name="moderation-appeal-list-create"),
    path("moderation/appeals/<uuid:public_id>/review/", ModerationAppealReviewView.as_view(), name="moderation-appeal-review"),
    path("moderation/staff/", ModerationStaffAccessView.as_view(), name="moderation-staff-access"),
    path("moderation/staff/<uuid:public_id>/", ModerationStaffAccessDetailView.as_view(), name="moderation-staff-access-detail"),
    path("moderation/sanctions/", AccountSanctionListCreateView.as_view(), name="account-sanction-list-create"),
    path("moderation/sanctions/<uuid:public_id>/review/", AccountSanctionReviewView.as_view(), name="account-sanction-review"),
    path("moderation/sanctions/appeals/", AccountSanctionAppealListCreateView.as_view(), name="account-sanction-appeal-list-create"),
    path("moderation/sanctions/appeals/<uuid:public_id>/review/", AccountSanctionAppealReviewView.as_view(), name="account-sanction-appeal-review"),
    path("tickets/<uuid:public_id>/", SupportTicketDetailView.as_view(), name="support-ticket-detail"),
    path("tickets/<uuid:public_id>/reply/", SupportTicketReplyView.as_view(), name="support-ticket-reply"),
    path("tickets/<uuid:public_id>/manage/", SupportTicketManageView.as_view(), name="support-ticket-manage"),
    path("tickets/<uuid:public_id>/evidence/", ModerationEvidenceView.as_view(), name="moderation-evidence"),
]
