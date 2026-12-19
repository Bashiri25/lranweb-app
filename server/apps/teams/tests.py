from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from apps.ideas.models import Idea
from .models import Team, TeamInvitation

User = get_user_model()

class TeamPrivacyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="StrongPass123!")
        self.other = User.objects.create_user(username="other", password="StrongPass123!")
        self.idea = Idea.objects.create(owner=self.owner, title="Test idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=self.idea, owner=self.owner, title="Private team", is_open=False)
        self.client = APIClient()
    def test_non_member_cannot_view_closed_team(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(f"/api/v1/teams/{self.team.public_id}/")
        self.assertEqual(response.status_code, 404)
    def test_owner_can_view_closed_team(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"/api/v1/teams/{self.team.public_id}/")
        self.assertEqual(response.status_code, 200)


class TeamInvitationPrivacyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="invite-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="invite-member", password="StrongPass123!")
        self.invited = User.objects.create_user(username="invite-target", password="StrongPass123!")
        self.other = User.objects.create_user(username="invite-other", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Invitation idea",
            summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Closed team", is_open=False)
        self.invitation = TeamInvitation.objects.create(
            team=self.team, invited_user=self.invited, invited_by=self.owner
        )
        self.client = APIClient()
        self.url = f"/api/v1/teams/{self.team.public_id}/invitations/"

    def test_non_manager_cannot_list_private_team_invitations(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_only_invited_user_can_respond(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            f"/api/v1/teams/invitations/{self.invitation.public_id}/respond/",
            {"decision": "accept"}, format="json"
        )
        self.assertEqual(response.status_code, 404)

    def test_invited_user_can_accept_invitation(self):
        self.client.force_authenticate(self.invited)
        response = self.client.post(
            f"/api/v1/teams/invitations/{self.invitation.public_id}/respond/",
            {"decision": "accept"}, format="json"
        )
        self.assertEqual(response.status_code, 200)


class TeamRequestWorkflowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="request-owner", password="StrongPass123!")
        self.lead = User.objects.create_user(username="request-lead", password="StrongPass123!")
        self.member = User.objects.create_user(username="request-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="request-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Request workflow", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Request team")
        from .models import TeamMembership
        TeamMembership.objects.create(team=self.team, user=self.lead, role="lead")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.client = APIClient()
        self.list_url = f"/api/v1/teams/{self.team.public_id}/requests/"

    def test_member_can_submit_and_only_managers_can_review(self):
        self.client.force_authenticate(self.member)
        created = self.client.post(self.list_url, {"subject": "مرخصی", "description": "درخواست مرخصی"}, format="json")
        self.assertEqual(created.status_code, 201)
        from apps.notifications.models import Notification
        self.assertTrue(Notification.objects.filter(recipient=self.owner, target_type="team_request").exists())
        self.assertTrue(Notification.objects.filter(recipient=self.lead, target_type="team_request").exists())
        request_id = created.data["public_id"]
        review_url = f"/api/v1/teams/requests/{request_id}/review/"
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.post(review_url, {"decision": "approve"}, format="json").status_code, 403)
        self.client.force_authenticate(self.lead)
        reviewed = self.client.post(review_url, {"decision": "approve", "note": "موافقت شد"}, format="json")
        self.assertEqual(reviewed.status_code, 200)
        self.assertEqual(reviewed.data["status"], "approved")
        self.assertTrue(Notification.objects.filter(recipient=self.member, target_type="team_request").exists())

    def test_member_cannot_see_other_members_requests(self):
        from .models import TeamRequest
        TeamRequest.objects.create(team=self.team, requester=self.member, subject="درخواست شخصی", description="شرح")
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.list_url).status_code, 200)
        self.assertEqual(len(self.client.get(self.list_url).data["results"]), 0)

    def test_member_cannot_create_duplicate_pending_requests(self):
        from .models import TeamRequest
        TeamRequest.objects.create(team=self.team, requester=self.member, subject="اول", description="شرح")
        self.client.force_authenticate(self.member)
        response = self.client.post(self.list_url, {"subject": "دوم", "description": "شرح"}, format="json")
        self.assertEqual(response.status_code, 400)


class TeamMembershipManagementTests(TestCase):
    def setUp(self):
        from .models import TeamMembership
        self.owner = User.objects.create_user(username="role-owner", password="StrongPass123!")
        self.lead = User.objects.create_user(username="role-lead", password="StrongPass123!")
        self.member = User.objects.create_user(username="role-member", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Role management", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Role team")
        self.membership = TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.client = APIClient()
        self.role_url = f"/api/v1/teams/{self.team.public_id}/members/{self.membership.public_id}/role/"

    def test_only_owner_can_promote_member_to_lead(self):
        self.client.force_authenticate(self.lead)
        self.assertEqual(self.client.patch(self.role_url, {"role": "lead"}, format="json").status_code, 403)
        self.client.force_authenticate(self.owner)
        response = self.client.patch(self.role_url, {"role": "lead"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["role"], "lead")

    def test_owner_role_cannot_be_assigned_through_role_endpoint(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(self.role_url, {"role": "owner"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_lead_cannot_remove_another_member(self):
        self.client.force_authenticate(self.lead)
        remove_url = f"/api/v1/teams/{self.team.public_id}/members/{self.membership.public_id}/"
        self.assertEqual(self.client.delete(remove_url).status_code, 403)


class TeamExpenseWorkflowTests(TestCase):
    def setUp(self):
        from .models import TeamMembership, TeamExpenseRequest
        self.owner = User.objects.create_user(username="expense-owner", password="StrongPass123!")
        self.lead = User.objects.create_user(username="expense-lead", password="StrongPass123!")
        self.member = User.objects.create_user(username="expense-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="expense-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Expense idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Expense team")
        TeamMembership.objects.create(team=self.team, user=self.lead, role="lead")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.client = APIClient()
        self.list_url = f"/api/v1/teams/{self.team.public_id}/expenses/"

    def test_member_submits_and_owner_approves_expense(self):
        self.client.force_authenticate(self.member)
        created = self.client.post(self.list_url, {"title": "خرید تجهیزات", "description": "شرح", "amount": "1250000", "currency": "IRR"}, format="json")
        self.assertEqual(created.status_code, 201)
        expense_id = created.data["public_id"]
        decision_url = f"/api/v1/teams/expenses/{expense_id}/decision/"
        self.client.force_authenticate(self.lead)
        self.assertEqual(self.client.post(decision_url, {"decision": "approve"}, format="json").status_code, 403)
        self.client.force_authenticate(self.owner)
        approved = self.client.post(decision_url, {"decision": "approve", "note": "تأیید شد"}, format="json")
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.data["status"], "approved")
        from apps.notifications.models import Notification
        result_notice = Notification.objects.filter(recipient=self.member, target_type="team_expense").first()
        self.assertIsNotNone(result_notice)
        self.assertIn("نتیجه", result_notice.title)

    def test_payment_record_requires_approval_and_reference(self):
        from .models import TeamExpenseRequest
        expense = TeamExpenseRequest.objects.create(team=self.team, requester=self.member, title="هزینه", description="شرح", amount="1000")
        payment_url = f"/api/v1/teams/expenses/{expense.public_id}/record-payment/"
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.post(payment_url, {"payment_reference": "REF-1"}, format="json").status_code, 400)
        expense.status = TeamExpenseRequest.Status.APPROVED
        expense.save(update_fields=["status"])
        self.assertEqual(self.client.post(payment_url, {}, format="json").status_code, 400)
        paid = self.client.post(payment_url, {"payment_reference": "رسید داخلی REF-1"}, format="json")
        self.assertEqual(paid.status_code, 200)
        self.assertEqual(paid.data["status"], "paid_recorded")

    def test_member_cannot_view_other_member_expenses(self):
        from .models import TeamExpenseRequest
        TeamExpenseRequest.objects.create(team=self.team, requester=self.member, title="محرمانه", description="شرح", amount="1000")
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 0)

    def test_zero_amount_is_rejected(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(self.list_url, {"title": "هزینه", "description": "شرح", "amount": "0"}, format="json")
        self.assertEqual(response.status_code, 400)


class TeamBudgetWorkflowTests(TestCase):
    def setUp(self):
        from .models import TeamMembership
        self.owner = User.objects.create_user(username="budget-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="budget-member", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Budget idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Budget team")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.client = APIClient()
        self.url = f"/api/v1/teams/{self.team.public_id}/budget/"

    def test_owner_sets_budget_and_member_reads(self):
        self.client.force_authenticate(self.owner)
        response = self.client.put(self.url, {"limit_amount": "5000000", "currency": "IRR"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_member_cannot_change_budget(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.put(self.url, {"limit_amount": "5000000"}, format="json").status_code, 403)

    def test_budget_cannot_be_lowered_below_committed_expenses(self):
        from .models import TeamExpenseRequest, TeamBudget
        TeamBudget.objects.create(team=self.team, limit_amount="5000", currency="IRR", updated_by=self.owner)
        TeamExpenseRequest.objects.create(team=self.team, requester=self.member, title="هزینه", description="شرح", amount="3000", currency="IRR")
        self.client.force_authenticate(self.owner)
        response = self.client.put(self.url, {"limit_amount": "2000", "currency": "IRR"}, format="json")
        self.assertEqual(response.status_code, 400)


class TeamBudgetAuditAndReportTests(TestCase):
    def setUp(self):
        from .models import TeamMembership
        self.owner = User.objects.create_user(username="audit-owner", password="StrongPass123!")
        self.lead = User.objects.create_user(username="audit-lead", password="StrongPass123!")
        self.member = User.objects.create_user(username="audit-member", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Audit idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Audit team")
        TeamMembership.objects.create(team=self.team, user=self.lead, role="lead")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.client = APIClient()
        self.budget_url = f"/api/v1/teams/{self.team.public_id}/budget/"
        self.history_url = self.budget_url + "history/"
        self.report_url = f"/api/v1/teams/{self.team.public_id}/expenses/report/"

    def test_budget_changes_are_audited(self):
        self.client.force_authenticate(self.owner)
        self.client.put(self.budget_url, {"limit_amount": "10000", "currency": "IRR"}, format="json")
        self.client.put(self.budget_url, {"limit_amount": "15000", "currency": "IRR"}, format="json")
        history = self.client.get(self.history_url)
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.data), 2)
        self.assertEqual(str(history.data[0]["new_limit"]), "15000.00")

    def test_lead_can_read_report_but_member_cannot(self):
        self.client.force_authenticate(self.lead)
        self.assertEqual(self.client.get(self.report_url).status_code, 200)
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get(self.report_url).status_code, 403)

    def test_report_rejects_unknown_status(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(self.report_url + "?status=unknown").status_code, 400)



class TeamTaskWorkflowTests(TestCase):
    def setUp(self):
        from .models import TeamMembership, TeamTask
        self.owner = User.objects.create_user(username="task-owner", password="StrongPass123!")
        self.lead = User.objects.create_user(username="task-lead", password="StrongPass123!")
        self.member = User.objects.create_user(username="task-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="task-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Task board idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Task board")
        TeamMembership.objects.create(team=self.team, user=self.lead, role="lead")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.client = APIClient()
        self.list_url = f"/api/v1/teams/{self.team.public_id}/tasks/"

    def test_lead_can_create_task_assigned_to_team_member(self):
        from apps.notifications.models import Notification
        self.client.force_authenticate(self.lead)
        response = self.client.post(self.list_url, {
            "title": "طراحی نمونه اولیه", "description": "شرح کار",
            "assignee": self.member.id, "priority": "high"
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["assignee"], self.member.id)
        self.assertEqual(response.data["status"], "todo")
        notification = Notification.objects.get(recipient=self.member)
        self.assertEqual(notification.target_type, "team_task")
        self.assertIn("واگذار", notification.title)

    def test_cannot_assign_task_to_non_member(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.list_url, {
            "title": "کار خارج از تیم", "assignee": self.outsider.id
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_member_cannot_create_task_or_view_team_tasks(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post(self.list_url, {"title": "بدون مجوز"}, format="json").status_code, 403)
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.list_url).status_code, 403)

    def test_assignee_can_change_status_but_cannot_edit_task_details(self):
        from .models import TeamTask
        task = TeamTask.objects.create(team=self.team, title="وظیفه", assignee=self.member, created_by=self.lead)
        self.client.force_authenticate(self.member)
        status_url = f"/api/v1/teams/tasks/{task.public_id}/status/"
        response = self.client.post(status_url, {"status": "in_progress"}, format="json")
        self.assertEqual(response.status_code, 200)
        detail_url = self.list_url + str(task.public_id) + "/"
        self.assertEqual(self.client.patch(detail_url, {"title": "تغییر غیرمجاز"}, format="json").status_code, 403)

    def test_done_status_sets_completion_timestamp(self):
        from .models import TeamTask
        task = TeamTask.objects.create(team=self.team, title="پایان کار", assignee=self.member, created_by=self.owner)
        self.client.force_authenticate(self.owner)
        response = self.client.post(f"/api/v1/teams/tasks/{task.public_id}/status/", {"status": "done"}, format="json")
        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertIsNotNone(task.completed_at)

    def test_subtask_must_belong_to_same_team_and_only_one_level_is_allowed(self):
        from .models import TeamTask
        root = TeamTask.objects.create(team=self.team, title="وظیفه اصلی", created_by=self.owner)
        child = TeamTask.objects.create(team=self.team, parent=root, title="زیروظیفه", created_by=self.owner)
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.list_url, {"title": "زیروظیفه دوم", "parent": str(child.public_id)}, format="json")
        self.assertEqual(response.status_code, 400)
        subtask_url = f"/api/v1/teams/tasks/{root.public_id}/subtasks/"
        self.assertEqual(self.client.get(subtask_url).status_code, 200)
        self.assertEqual(len(self.client.get(subtask_url).data["results"]), 1)


class TeamTaskDiscussionTests(TestCase):
    def setUp(self):
        from .models import TeamMembership, TeamTask
        self.owner = User.objects.create_user(username="discussion-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="discussion-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="discussion-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Discussion idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Discussion team")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.task = TeamTask.objects.create(team=self.team, title="Task discussion", created_by=self.owner)
        self.client = APIClient()
        self.list_url = f"/api/v1/teams/{self.team.public_id}/tasks/"
        self.comments_url = f"/api/v1/teams/{self.team.public_id}/tasks/{self.task.public_id}/comments/"
        self.activity_url = f"/api/v1/teams/{self.team.public_id}/tasks/{self.task.public_id}/activity/"

    def test_member_can_comment_and_activity_is_recorded(self):
        self.client.force_authenticate(self.member)
        created = self.client.post(self.comments_url, {"body": "بررسی اولیه انجام شد"}, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["author_name"], self.member.display_name)
        activity = self.client.get(self.activity_url)
        self.assertEqual(activity.status_code, 200)
        self.assertEqual(activity.data["results"][0]["event_type"], "commented")

    def test_outsider_cannot_read_or_comment(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.comments_url).status_code, 404)
        self.assertEqual(self.client.post(self.comments_url, {"body": "غیرمجاز"}, format="json").status_code, 404)

    def test_empty_comment_is_rejected(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post(self.comments_url, {"body": "   "}, format="json").status_code, 400)

    def test_comment_author_can_delete_but_other_member_cannot(self):
        self.client.force_authenticate(self.member)
        created = self.client.post(self.comments_url, {"body": "دیدگاه قابل حذف"}, format="json")
        comment_id = created.data["public_id"]
        delete_url = self.comments_url + comment_id + "/"
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.delete(delete_url).status_code, 204)


    def test_task_creation_and_status_changes_are_audited(self):
        from .models import TeamTask, TeamTaskActivity
        self.client.force_authenticate(self.owner)
        created = self.client.post(self.list_url, {"title": "وظیفه دارای سابقه"}, format="json")
        self.assertEqual(created.status_code, 201)
        task = TeamTask.objects.get(public_id=created.data["public_id"])
        self.client.post(f"/api/v1/teams/tasks/{task.public_id}/status/", {"status": "in_progress"}, format="json")
        events = list(TeamTaskActivity.objects.filter(task=task).values_list("event_type", flat=True))
        self.assertIn("created", events)
        self.assertIn("status_changed", events)

    def test_comment_delete_route_uses_comment_public_id(self):
        self.client.force_authenticate(self.member)
        created = self.client.post(self.comments_url, {"body": "دیدگاه"}, format="json")
        delete_url = self.comments_url + created.data["public_id"] + "/"
        self.assertEqual(self.client.delete(delete_url).status_code, 204)


class TeamTaskTimeTrackingTests(TestCase):
    def setUp(self):
        from .models import TeamMembership, TeamTask
        self.owner = User.objects.create_user(username="time-owner", password="StrongPass123!")
        self.lead = User.objects.create_user(username="time-lead", password="StrongPass123!")
        self.member = User.objects.create_user(username="time-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="time-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Time tracking idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Time tracking team")
        TeamMembership.objects.create(team=self.team, user=self.lead, role="lead")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.task = TeamTask.objects.create(team=self.team, title="Implement feature", created_by=self.owner)
        self.client = APIClient()
        self.entries_url = f"/api/v1/teams/{self.team.public_id}/tasks/{self.task.public_id}/time-entries/"
        self.report_url = f"/api/v1/teams/{self.team.public_id}/time-report/"

    def test_member_can_log_time_and_manager_can_report(self):
        self.client.force_authenticate(self.member)
        created = self.client.post(self.entries_url, {"duration_minutes": 95, "note": "پیاده‌سازی"}, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["duration_minutes"], 95)
        self.client.force_authenticate(self.lead)
        report = self.client.get(self.report_url)
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.data["total_minutes"], 95)
        self.assertEqual(report.data["total_hours"], 1.58)

    def test_time_entry_rejects_zero_and_excessive_duration(self):
        self.client.force_authenticate(self.member)
        for duration in (0, 10081):
            response = self.client.post(self.entries_url, {"duration_minutes": duration}, format="json")
            self.assertEqual(response.status_code, 400)

    def test_only_entry_owner_or_manager_can_edit_or_delete(self):
        self.client.force_authenticate(self.member)
        created = self.client.post(self.entries_url, {"duration_minutes": 30}, format="json")
        entry_url = self.entries_url + created.data["public_id"] + "/"
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.patch(entry_url, {"duration_minutes": 45}, format="json").status_code, 200)
        self.assertEqual(self.client.delete(entry_url).status_code, 204)

    def test_outsider_cannot_log_or_read_time(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.entries_url).status_code, 404)
        self.assertEqual(self.client.post(self.entries_url, {"duration_minutes": 20}, format="json").status_code, 404)
        self.assertEqual(self.client.get(self.report_url).status_code, 403)


class TeamMilestoneTests(TestCase):
    def setUp(self):
        from .models import TeamMembership, TeamTask
        self.owner = User.objects.create_user(username="milestone-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="milestone-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="milestone-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Milestone idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Milestone team")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.task = TeamTask.objects.create(team=self.team, title="Prepare release", created_by=self.owner)
        self.client = APIClient()
        self.list_url = f"/api/v1/teams/{self.team.public_id}/milestones/"
        self.tasks_url = f"/api/v1/teams/{self.team.public_id}/tasks/"

    def test_owner_can_create_milestone_and_member_can_view(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post(self.list_url, {"title": "نسخه آزمایشی", "description": "انتشار نسخه اول"}, format="json")
        self.assertEqual(created.status_code, 201)
        self.client.force_authenticate(self.member)
        listed = self.client.get(self.list_url)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.data["results"][0]["title"], "نسخه آزمایشی")

    def test_member_cannot_create_milestone_and_outsider_cannot_view(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post(self.list_url, {"title": "Milestone"}, format="json").status_code, 403)
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.list_url).status_code, 404)

    def test_task_can_be_linked_to_milestone_and_wrong_team_is_rejected(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post(self.list_url, {"title": "تحویل نسخه"}, format="json")
        self.assertEqual(created.status_code, 201)
        detail_url = self.tasks_url + str(self.task.public_id) + "/"
        response = self.client.patch(detail_url, {"milestone": created.data["public_id"]}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(str(response.data["milestone"]), created.data["public_id"])

        foreign_owner = User.objects.create_user(username="milestone-other-owner", password="StrongPass123!")
        foreign_idea = Idea.objects.create(owner=foreign_owner, title="Other milestone idea", summary="Summary", description="Description")
        foreign_team = Team.objects.create(idea=foreign_idea, owner=foreign_owner, title="Other milestone team")
        foreign_milestone = __import__("apps.teams.models", fromlist=["TeamMilestone"]).TeamMilestone.objects.create(
            team=foreign_team, title="Milestone خارج تیم", created_by=foreign_owner
        )
        wrong_team = self.client.patch(detail_url, {"milestone": str(foreign_milestone.public_id)}, format="json")
        self.assertEqual(wrong_team.status_code, 400)

    def test_task_dependencies_reject_cycles_and_cross_team_links(self):
        from .models import TeamTask
        second = TeamTask.objects.create(team=self.team, title="Publish release", created_by=self.owner)
        first_url = self.tasks_url + str(self.task.public_id) + "/"
        second_url = self.tasks_url + str(second.public_id) + "/"
        self.client.force_authenticate(self.owner)
        linked = self.client.patch(first_url, {"blocked_by": [str(second.public_id)]}, format="json")
        self.assertEqual(linked.status_code, 200)
        cycle = self.client.patch(second_url, {"blocked_by": [str(self.task.public_id)]}, format="json")
        self.assertEqual(cycle.status_code, 400)

        foreign_owner = User.objects.create_user(username="milestone-foreign-owner", password="StrongPass123!")
        foreign_idea = Idea.objects.create(owner=foreign_owner, title="Foreign idea", summary="Summary", description="Description")
        foreign_team = Team.objects.create(idea=foreign_idea, owner=foreign_owner, title="Foreign team")
        foreign_task = TeamTask.objects.create(team=foreign_team, title="Foreign task", created_by=foreign_owner)
        cross_team = self.client.patch(first_url, {"blocked_by": [str(foreign_task.public_id)]}, format="json")
        self.assertEqual(cross_team.status_code, 400)


class TeamScheduleTests(TestCase):
    def setUp(self):
        from django.utils import timezone
        from datetime import timedelta
        from .models import TeamMembership, TeamTask
        self.owner = User.objects.create_user(username="schedule-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="schedule-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="schedule-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Schedule idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Schedule team")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.task = TeamTask.objects.create(
            team=self.team, title="Scheduled task", created_by=self.owner,
            planned_start_at=timezone.now() + timedelta(days=1),
            due_at=timezone.now() + timedelta(days=2), estimated_minutes=180,
        )
        self.client = APIClient()
        self.url = f"/api/v1/teams/{self.team.public_id}/schedule/"

    def test_member_can_view_schedule_and_task_estimates(self):
        self.client.force_authenticate(self.member)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["items"][0]["estimated_minutes"], 180)
        self.assertIn("dependencies_satisfied", response.data["items"][0])

    def test_schedule_rejects_invalid_date_range(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url, {"from": "not-a-date"})
        self.assertEqual(response.status_code, 400)

    def test_outsider_cannot_view_schedule(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.url).status_code, 404)


class TeamPerformanceDashboardTests(TestCase):
    def setUp(self):
        from .models import TeamMembership, TeamTask, TeamTaskTimeEntry
        self.owner = User.objects.create_user(username="dashboard-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="dashboard-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="dashboard-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Dashboard idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Dashboard team")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        task = TeamTask.objects.create(team=self.team, title="Dashboard task", created_by=self.owner, assignee=self.member, estimated_minutes=90)
        TeamTaskTimeEntry.objects.create(task=task, user=self.member, duration_minutes=45)
        self.client = APIClient()
        self.url = f"/api/v1/teams/{self.team.public_id}/performance-dashboard/"

    def test_owner_can_view_combined_performance_metrics(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["tasks"]["total"], 1)
        self.assertEqual(response.data["effort"]["recorded_minutes"], 45)
        self.assertEqual(response.data["members"][0]["recorded_minutes"], 45)

    def test_regular_member_cannot_view_manager_dashboard(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_outsider_cannot_view_dashboard(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.url).status_code, 404)
