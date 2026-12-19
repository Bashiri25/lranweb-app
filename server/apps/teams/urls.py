from django.urls import path
from .views import TeamTaskCommentListCreateView, TeamTaskCommentDeleteView, TeamTaskActivityListView, TeamTaskListCreateView, TeamTaskDetailView, TeamTaskStatusView, TeamTaskSubtaskListView, TeamListCreateView, TeamDetailView, TeamInvitationListCreateView, InvitationRespondView, TeamRequestListCreateView, TeamRequestReviewView, TeamMembershipListView, TeamMembershipRoleView, TeamMembershipRemoveView, TeamExpenseRequestListCreateView, TeamExpenseDecisionView, TeamExpensePaymentRecordView, TeamBudgetView, TeamBudgetHistoryView, TeamExpenseReportView

urlpatterns = [
    path("<uuid:team_id>/tasks/<uuid:public_id>/comments/", TeamTaskCommentListCreateView.as_view(), name="team-task-comments"),
    path("<uuid:team_id>/tasks/<uuid:public_id>/comments/<uuid:comment_id>/", TeamTaskCommentDeleteView.as_view(), name="team-task-comment-delete"),
    path("<uuid:team_id>/tasks/<uuid:public_id>/activity/", TeamTaskActivityListView.as_view(), name="team-task-activity"),
    path("<uuid:team_id>/tasks/", TeamTaskListCreateView.as_view(), name="team-task-list"),
    path("<uuid:team_id>/tasks/<uuid:public_id>/", TeamTaskDetailView.as_view(), name="team-task-detail"),
    path("tasks/<uuid:public_id>/status/", TeamTaskStatusView.as_view(), name="team-task-status"),
    path("tasks/<uuid:public_id>/subtasks/", TeamTaskSubtaskListView.as_view(), name="team-task-subtasks"),
    path("", TeamListCreateView.as_view(), name="team-list-create"),
    path("<uuid:public_id>/", TeamDetailView.as_view(), name="team-detail"),
    path("<uuid:team_id>/invitations/", TeamInvitationListCreateView.as_view(), name="team-invitations"),
    path("invitations/<uuid:public_id>/respond/", InvitationRespondView.as_view(), name="invitation-respond"),
    path("<uuid:team_id>/requests/", TeamRequestListCreateView.as_view(), name="team-requests"),
    path("requests/<uuid:public_id>/review/", TeamRequestReviewView.as_view(), name="team-request-review"),
    path("<uuid:team_id>/members/", TeamMembershipListView.as_view(), name="team-members"),
    path("<uuid:team_id>/members/<uuid:membership_id>/role/", TeamMembershipRoleView.as_view(), name="team-member-role"),
    path("<uuid:team_id>/members/<uuid:membership_id>/", TeamMembershipRemoveView.as_view(), name="team-member-remove"),
    path("<uuid:team_id>/expenses/", TeamExpenseRequestListCreateView.as_view(), name="team-expense-requests"),
    path("<uuid:team_id>/expenses/report/", TeamExpenseReportView.as_view(), name="team-expense-report"),
    path("<uuid:team_id>/budget/", TeamBudgetView.as_view(), name="team-budget"),
    path("<uuid:team_id>/budget/history/", TeamBudgetHistoryView.as_view(), name="team-budget-history"),
    path("expenses/<uuid:public_id>/decision/", TeamExpenseDecisionView.as_view(), name="team-expense-decision"),
    path("expenses/<uuid:public_id>/record-payment/", TeamExpensePaymentRecordView.as_view(), name="team-expense-payment-record"),
]
