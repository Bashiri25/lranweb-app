from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from django.utils import timezone
from apps.commercial.models import PlatformManagerAccount
from .models import (
    SupportTicket, SupportTicketMessage, ModerationAuditLog,
    AccountSanction, AccountSanctionAppeal, AccountSanctionAuditLog,
    ModerationStaffAccess, ModerationStaffAuditLog, AccountUserReport, AccountUserReportAuditLog,
)
from apps.messaging.models import Conversation, Participant, Message
from apps.notifications.models import Notification

User = get_user_model()


class SupportTicketAccessTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="ticket_owner", password="test-pass-123")
        self.other = User.objects.create_user(username="ticket_other", password="test-pass-123")
        self.manager_user = User.objects.create_user(username="ticket_manager", password="test-pass-123")
        self.manager = PlatformManagerAccount.objects.create(user=self.manager_user, slot=PlatformManagerAccount.Slot.FIRST)
        self.ticket = SupportTicket.objects.create(user=self.owner, kind=SupportTicket.Kind.REPORT, subject="گزارش مشکل", description="شرح گزارش")

    def test_user_cannot_read_another_users_ticket(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(reverse("support-ticket-detail", kwargs={"public_id": self.ticket.public_id}))
        self.assertEqual(response.status_code, 404)

    def test_manager_can_reply_and_user_sees_public_reply(self):
        self.client.force_authenticate(self.manager_user)
        response = self.client.post(reverse("support-ticket-reply", kwargs={"public_id": self.ticket.public_id}), {"body": "گزارش شما بررسی شد."}, format="json")
        self.assertEqual(response.status_code, 201)
        self.client.force_authenticate(self.owner)
        detail = self.client.get(reverse("support-ticket-detail", kwargs={"public_id": self.ticket.public_id}))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.data["messages"]), 1)

    def test_internal_note_is_hidden_from_ticket_owner(self):
        self.client.force_authenticate(self.manager_user)
        response = self.client.post(reverse("support-ticket-reply", kwargs={"public_id": self.ticket.public_id}), {"body": "یادداشت داخلی", "is_internal": True}, format="json")
        self.assertEqual(response.status_code, 201)
        self.client.force_authenticate(self.owner)
        detail = self.client.get(reverse("support-ticket-detail", kwargs={"public_id": self.ticket.public_id}))
        self.assertEqual(detail.data["messages"], [])

    def test_regular_user_cannot_create_internal_note(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(reverse("support-ticket-reply", kwargs={"public_id": self.ticket.public_id}), {"body": "یادداشت", "is_internal": True}, format="json")
        self.assertEqual(response.status_code, 403)



class ModerationReportTests(APITestCase):
    def setUp(self):
        self.reporter = User.objects.create_user(username="reporter_user", password="test-pass-123")
        self.reported = User.objects.create_user(username="reported_user", password="test-pass-123")
        self.outsider = User.objects.create_user(username="report_outsider", password="test-pass-123")
        self.manager_user = User.objects.create_user(username="moderation_manager", password="test-pass-123")
        self.manager = PlatformManagerAccount.objects.create(
            user=self.manager_user, slot=PlatformManagerAccount.Slot.FIRST
        )
        self.conversation = Conversation.objects.create(
            created_by=self.reporter,
            title="گفتگوی خصوصی مورد گزارش",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.reporter)
        Participant.objects.create(conversation=self.conversation, user=self.reported)
        self.message = Message.objects.create(
            conversation=self.conversation, sender=self.reported,
            body="متن پیام مورد گزارش",
        )
        self.context_message = Message.objects.create(
            conversation=self.conversation, sender=self.reporter,
            body="پیام زمینه برای بررسی منصفانه",
        )
        self.report_payload = {
            "conversation_id": str(self.conversation.public_id),
            "message_id": str(self.message.public_id),
            "category": "harassment",
            "reason": "این پیام حاوی رفتار آزاردهنده و نقض قوانین است.",
        }

    def test_member_can_report_message_and_manager_can_review_private_evidence(self):
        self.client.force_authenticate(self.reporter)
        response = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        self.assertEqual(response.status_code, 201, response.data)
        ticket_id = response.data["ticket"]["public_id"]
        self.assertIsNone(response.data["ticket"]["report_evidence"])
        ticket = SupportTicket.objects.get(public_id=ticket_id)
        self.assertEqual(ticket.reported_user, self.reported)
        self.assertEqual(ticket.reported_message_body_snapshot, "متن پیام مورد گزارش")

        self.message.body = "متن پیام بعد از ویرایش"
        self.message.save(update_fields=["body"])
        self.context_message.body = "پیام زمینه ویرایش‌شده بعد از گزارش"
        self.context_message.save(update_fields=["body"])
        Participant.objects.filter(
            conversation=self.conversation, user=self.reported
        ).update(is_active=False)
        self.client.force_authenticate(self.manager_user)
        evidence = self.client.get(reverse("moderation-evidence", kwargs={"public_id": ticket_id}))
        self.assertEqual(evidence.status_code, 200, evidence.data)
        self.assertEqual(evidence.data["reported_message_snapshot"]["body"], "متن پیام مورد گزارش")
        self.assertEqual(evidence.data["messages"][0]["body"], "متن پیام بعد از ویرایش")
        self.assertTrue(evidence.data["messages"][0]["is_reported_message"])
        self.assertEqual(len(evidence.data["participants"]), 2)
        snapshot = evidence.data["conversation_snapshot"]
        self.assertEqual(snapshot["message_count"], 2)
        self.assertFalse(snapshot["truncated"])
        self.assertEqual(snapshot["participant_count"], 2)
        self.assertFalse(snapshot["participants_truncated"])
        self.assertEqual(
            snapshot["messages"][0]["body"], "متن پیام مورد گزارش"
        )
        self.assertEqual(
            snapshot["messages"][1]["body"], "پیام زمینه برای بررسی منصفانه"
        )
        reported_participant = next(
            row for row in snapshot["participants"]
            if row["user_id"] == str(self.reported.public_id)
        )
        self.assertTrue(reported_participant["is_active"])
        current_participant = next(
            row for row in evidence.data["participants"]
            if row["user_id"] == str(self.reported.public_id)
        )
        self.assertFalse(current_participant["is_active"])
        self.assertEqual(
            ModerationAuditLog.objects.filter(
                ticket=ticket, actor=self.manager_user,
                action=ModerationAuditLog.Action.EVIDENCE_VIEWED,
            ).count(),
            1,
        )

    def test_moderation_audit_records_cannot_be_edited_or_deleted(self):
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        ticket = SupportTicket.objects.get(public_id=created.data["ticket"]["public_id"])
        self.client.force_authenticate(self.manager_user)
        self.client.get(reverse("moderation-evidence", kwargs={"public_id": ticket.public_id}))
        audit = ModerationAuditLog.objects.get(ticket=ticket)
        with self.assertRaises(ValueError):
            audit.save()
        with self.assertRaises(ValueError):
            audit.delete()
        with self.assertRaises(ValueError):
            ModerationAuditLog.objects.filter(pk=audit.pk).update(metadata={"tampered": True})
        with self.assertRaises(ValueError):
            ModerationAuditLog.objects.filter(pk=audit.pk).delete()
        self.assertTrue(ModerationAuditLog.objects.filter(pk=audit.pk).exists())

    def test_report_time_evidence_survives_conversation_deletion(self):
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        ticket_id = created.data["ticket"]["public_id"]
        self.conversation.delete()
        self.client.force_authenticate(self.manager_user)
        evidence = self.client.get(
            reverse("moderation-evidence", kwargs={"public_id": ticket_id})
        )
        self.assertEqual(evidence.status_code, 200, evidence.data)
        self.assertIsNone(evidence.data["conversation"])
        self.assertEqual(
            evidence.data["conversation_snapshot"]["messages"][0]["body"],
            "متن پیام مورد گزارش",
        )
        self.assertTrue(ModerationAuditLog.objects.filter(
            ticket__public_id=ticket_id,
            action=ModerationAuditLog.Action.EVIDENCE_VIEWED,
        ).exists())

    def test_manager_only_queue_lists_reports(self):
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        self.assertEqual(created.status_code, 201)
        self.client.force_authenticate(self.manager_user)
        response = self.client.get(reverse("moderation-case-list"))
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["pagination"]["total"], 1)
        self.assertEqual(response.data["results"][0]["kind"], SupportTicket.Kind.REPORT)

    def test_non_manager_cannot_access_moderation_queue(self):
        self.client.force_authenticate(self.reporter)
        response = self.client.get(reverse("moderation-case-list"))
        self.assertEqual(response.status_code, 403)

    def test_non_manager_cannot_view_private_report_evidence(self):
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        ticket_id = created.data["ticket"]["public_id"]
        response = self.client.get(reverse("moderation-evidence", kwargs={"public_id": ticket_id}))
        self.assertEqual(response.status_code, 403)
        self.assertFalse(ModerationAuditLog.objects.filter(
            action=ModerationAuditLog.Action.EVIDENCE_VIEWED
        ).exists())

    def test_non_participant_cannot_report_or_discover_private_conversation(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(SupportTicket.objects.filter(kind=SupportTicket.Kind.REPORT).count(), 0)

    def test_duplicate_active_report_reuses_existing_case(self):
        self.client.force_authenticate(self.reporter)
        first = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        second = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertTrue(second.data["reused"])
        self.assertEqual(first.data["ticket"]["public_id"], second.data["ticket"]["public_id"])
        self.assertEqual(SupportTicket.objects.filter(kind=SupportTicket.Kind.REPORT).count(), 1)

    def test_repeated_report_can_append_new_details_without_duplicate_messages(self):
        self.client.force_authenticate(self.reporter)
        first = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        follow_up = dict(self.report_payload)
        follow_up["reason"] = "این گزارش یک توضیح تکمیلی مهم درباره زمینه پیام دارد."
        second = self.client.post(
            reverse("conversation-report-create"), follow_up, format="json"
        )
        third = self.client.post(
            reverse("conversation-report-create"), follow_up, format="json"
        )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertTrue(second.data["additional_information_added"])
        self.assertEqual(third.status_code, 200)
        self.assertFalse(third.data["additional_information_added"])
        ticket = SupportTicket.objects.get(
            public_id=first.data["ticket"]["public_id"]
        )
        self.assertEqual(
            ticket.messages.filter(sender=self.reporter).count(), 1
        )

    def test_manager_can_record_audited_decision(self):
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        ticket_id = created.data["ticket"]["public_id"]
        self.client.force_authenticate(self.manager_user)
        response = self.client.patch(
            reverse("support-ticket-manage", kwargs={"public_id": ticket_id}),
            {
                "decision": "warning",
                "decision_note": "پس از بررسی شواهد، اخطار ثبت شد.",
                "status": SupportTicket.Status.RESOLVED,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        ticket = SupportTicket.objects.get(public_id=ticket_id)
        self.assertEqual(ticket.decision, "warning")
        self.assertEqual(ticket.decided_by, self.manager_user)
        self.assertIsNotNone(ticket.decided_at)
        self.assertEqual(
            ModerationAuditLog.objects.filter(
                ticket=ticket, action=ModerationAuditLog.Action.DECISION_RECORDED
            ).count(),
            1,
        )
        self.assertEqual(
            ModerationAuditLog.objects.filter(
                ticket=ticket, action=ModerationAuditLog.Action.TICKET_UPDATED
            ).count(),
            1,
        )
        self.assertTrue(Notification.objects.filter(
            recipient=self.reporter, target_type="support_ticket",
            target_id=str(ticket.public_id), title="نتیجه بررسی گزارش شما",
        ).exists())
        self.client.force_authenticate(self.reporter)
        detail = self.client.get(
            reverse("support-ticket-detail", kwargs={"public_id": ticket_id})
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["moderation_result"]["decision"], "warning")

    def test_manager_can_assign_case_to_another_active_manager_with_audit(self):
        second_user = User.objects.create_user(username="moderation_manager_two", password="test-pass-123")
        second_manager = PlatformManagerAccount.objects.create(
            user=second_user, slot=PlatformManagerAccount.Slot.SECOND
        )
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        ticket_id = created.data["ticket"]["public_id"]
        self.client.force_authenticate(self.manager_user)
        response = self.client.patch(
            reverse("support-ticket-manage", kwargs={"public_id": ticket_id}),
            {"assigned_manager": second_manager.pk}, format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        ticket = SupportTicket.objects.get(public_id=ticket_id)
        self.assertEqual(ticket.assigned_manager_id, second_manager.pk)
        audit = ModerationAuditLog.objects.filter(
            ticket=ticket, action=ModerationAuditLog.Action.TICKET_UPDATED
        ).first()
        self.assertEqual(audit.metadata["assigned_manager_id"], second_manager.pk)

    def test_generic_ticket_endpoint_rejects_unlinked_moderation_reports(self):
        self.client.force_authenticate(self.reporter)
        response = self.client.post(
            reverse("support-tickets"),
            {"kind": "report", "subject": "گزارش تخلف", "description": "شرح گزارش"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_content_removal_soft_deletes_only_the_reported_message_and_preserves_snapshot(self):
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        ticket_id = created.data["ticket"]["public_id"]
        self.client.force_authenticate(self.manager_user)
        response = self.client.patch(
            reverse("support-ticket-manage", kwargs={"public_id": ticket_id}),
            {
                "decision": "content_removed",
                "decision_note": "این پیام پس از بررسی ناقض قوانین تشخیص داده شد.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.message.refresh_from_db()
        self.assertIsNotNone(self.message.deleted_at)
        self.context_message.refresh_from_db()
        self.assertIsNone(self.context_message.deleted_at)
        evidence = self.client.get(
            reverse("moderation-evidence", kwargs={"public_id": ticket_id})
        )
        self.assertEqual(
            evidence.data["conversation_snapshot"]["messages"][0]["body"],
            "متن پیام مورد گزارش",
        )
        self.assertTrue(evidence.data["messages"][0]["is_deleted"])

    def test_content_removal_requires_a_specific_reported_message(self):
        payload = dict(self.report_payload)
        payload.pop("message_id")
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), payload, format="json"
        )
        self.assertEqual(created.status_code, 201)
        self.client.force_authenticate(self.manager_user)
        response = self.client.patch(
            reverse("support-ticket-manage", kwargs={"public_id": created.data["ticket"]["public_id"]}),
            {"decision": "content_removed", "decision_note": "حذف محتوا بدون پیام هدف."},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_warning_notifies_the_reported_user(self):
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        self.client.force_authenticate(self.manager_user)
        response = self.client.patch(
            reverse("support-ticket-manage", kwargs={"public_id": created.data["ticket"]["public_id"]}),
            {"decision": "warning", "decision_note": "لطفاً قوانین گفتگو را رعایت کن."},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(Notification.objects.filter(
            recipient=self.reported, title="اخطار درباره رعایت قوانین گفتگو",
            target_type="support_ticket",
        ).exists())

    def test_manager_cannot_record_decision_without_reason(self):
        self.client.force_authenticate(self.reporter)
        created = self.client.post(
            reverse("conversation-report-create"), self.report_payload, format="json"
        )
        ticket_id = created.data["ticket"]["public_id"]
        self.client.force_authenticate(self.manager_user)
        response = self.client.patch(
            reverse("support-ticket-manage", kwargs={"public_id": ticket_id}),
            {"decision": "warning", "decision_note": ""},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(SupportTicket.objects.get(public_id=ticket_id).decision, "")



class ModerationAppealTests(APITestCase):
    def setUp(self):
        self.reporter = User.objects.create_user(username="appeal_reporter", password="test-pass-123")
        self.reported = User.objects.create_user(username="appeal_reported", password="test-pass-123")
        self.manager_user = User.objects.create_user(username="appeal_manager", password="test-pass-123")
        self.manager = PlatformManagerAccount.objects.create(
            user=self.manager_user, slot=PlatformManagerAccount.Slot.FIRST
        )
        self.conversation = Conversation.objects.create(
            created_by=self.reporter, title="گفتگوی خصوصی", 
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.reporter)
        Participant.objects.create(conversation=self.conversation, user=self.reported)
        self.message = Message.objects.create(
            conversation=self.conversation, sender=self.reported, body="پیام مورد اعتراض"
        )
        self.ticket = SupportTicket.objects.create(
            user=self.reporter, kind=SupportTicket.Kind.REPORT,
            subject="گزارش پیام", description="شرح گزارش",
            reported_conversation=self.conversation, reported_message=self.message,
            reported_user=self.reported, reported_message_body_snapshot=self.message.body,
            decision="content_removed", decision_note="حذف پیام",
            decided_by=self.manager_user, decided_at=timezone.now(),
            status=SupportTicket.Status.RESOLVED,
        )
        self.message.deleted_at = timezone.now()
        self.message.save(update_fields=["deleted_at"])

    def test_only_reported_user_can_appeal_and_manager_can_review(self):
        self.client.force_authenticate(self.reporter)
        denied = self.client.post(reverse("moderation-appeal-list-create"), {
            "ticket_id": str(self.ticket.public_id), "body": "این اعتراض باید توسط شخص گزارش‌شده ثبت شود."
        }, format="json")
        self.assertEqual(denied.status_code, 404)

        self.client.force_authenticate(self.reported)
        eligible = self.client.get(reverse("moderation-appeal-list-create"))
        self.assertEqual(eligible.status_code, 200)
        self.assertEqual(
            eligible.data["eligible_tickets"][0]["ticket_id"],
            str(self.ticket.public_id),
        )
        self.assertNotIn("conversation_snapshot", eligible.data["eligible_tickets"][0])
        created = self.client.post(reverse("moderation-appeal-list-create"), {
            "ticket_id": str(self.ticket.public_id),
            "body": "با این تصمیم مخالفم و درخواست بررسی دوباره شواهد را دارم.",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data["status"], "pending")
        self.assertEqual(
            ModerationAuditLog.objects.filter(
                ticket=self.ticket, action=ModerationAuditLog.Action.APPEAL_SUBMITTED
            ).count(), 1
        )

        self.client.force_authenticate(self.manager_user)
        queue = self.client.get(reverse("moderation-appeal-list-create"))
        self.assertEqual(queue.status_code, 200)
        self.assertEqual(len(queue.data["results"]), 1)
        self.message.body = "ویرایش مجاز پس از ثبت گزارش"
        self.message.save(update_fields=["body"])
        reviewed = self.client.patch(
            reverse("moderation-appeal-review", kwargs={"public_id": created.data["public_id"]}),
            {"outcome": "overturned", "review_note": "با توجه به مستندات، رأی قبلی نقض شد."},
            format="json",
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.data)
        self.message.refresh_from_db()
        self.ticket.refresh_from_db()
        self.assertIsNone(self.message.deleted_at)
        self.assertEqual(self.message.body, "ویرایش مجاز پس از ثبت گزارش")
        self.assertEqual(self.ticket.decision, "no_violation")
        self.assertEqual(
            ModerationAuditLog.objects.filter(
                ticket=self.ticket, action=ModerationAuditLog.Action.APPEAL_REVIEWED
            ).count(), 1
        )

    def test_appeal_can_be_submitted_only_once(self):
        self.client.force_authenticate(self.reported)
        payload = {
            "ticket_id": str(self.ticket.public_id),
            "body": "درخواست دارم این رأی با بررسی دقیق‌تر دوباره ارزیابی شود.",
        }
        first = self.client.post(reverse("moderation-appeal-list-create"), payload, format="json")
        second = self.client.post(reverse("moderation-appeal-list-create"), payload, format="json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 400)

    def test_appeal_submission_is_rejected_after_fourteen_days(self):
        from datetime import timedelta
        self.ticket.decided_at = timezone.now() - timedelta(days=15)
        self.ticket.save(update_fields=["decided_at"])
        self.client.force_authenticate(self.reported)
        response = self.client.post(reverse("moderation-appeal-list-create"), {
            "ticket_id": str(self.ticket.public_id),
            "body": "درخواست دارم این رأی با بررسی دقیق‌تر دوباره ارزیابی شود.",
        }, format="json")
        self.assertEqual(response.status_code, 400)


class AccountSanctionWorkflowTests(APITestCase):
    def setUp(self):
        self.manager_one_user = User.objects.create_user(username="sanction_manager_one", password="test-pass-123")
        self.manager_two_user = User.objects.create_user(username="sanction_manager_two", password="test-pass-123")
        self.manager_one = PlatformManagerAccount.objects.create(
            user=self.manager_one_user, slot=PlatformManagerAccount.Slot.FIRST
        )
        self.manager_two = PlatformManagerAccount.objects.create(
            user=self.manager_two_user, slot=PlatformManagerAccount.Slot.SECOND
        )
        self.target = User.objects.create_user(username="sanction_target", password="test-pass-123")

    def test_temporary_sanction_requires_two_managers_and_blocks_jwt_access(self):
        from datetime import timedelta
        from rest_framework.test import APIRequestFactory
        from rest_framework.exceptions import AuthenticationFailed
        from apps.accounts.authentication import SanctionAwareJWTAuthentication

        self.client.force_authenticate(self.manager_one_user)
        created = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.target.public_id),
            "kind": AccountSanction.Kind.TEMPORARY,
            "duration_days": 7,
            "reason": "تکرار تخلف پس از اخطار قبلی و نقض مقررات استفاده.",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        sanction = AccountSanction.objects.get(public_id=created.data["public_id"])
        self.assertEqual(sanction.status, AccountSanction.Status.PENDING)
        self.assertIsNone(sanction.approved_at)

        same_manager = self.client.post(
            reverse("account-sanction-review", kwargs={"public_id": sanction.public_id}),
            {"decision": "approve"}, format="json",
        )
        self.assertEqual(same_manager.status_code, 403)

        self.client.force_authenticate(self.manager_two_user)
        approved = self.client.post(
            reverse("account-sanction-review", kwargs={"public_id": sanction.public_id}),
            {"decision": "approve"}, format="json",
        )
        self.assertEqual(approved.status_code, 200, approved.data)
        sanction.refresh_from_db()
        self.assertEqual(sanction.status, AccountSanction.Status.ACTIVE)
        self.assertEqual(sanction.approved_by, self.manager_two_user)
        self.assertAlmostEqual(
            (sanction.expires_at - sanction.starts_at).total_seconds(),
            timedelta(days=7).total_seconds(),
            delta=2,
        )

        self.client.force_authenticate(user=None)
        login = self.client.post(reverse("token_obtain_pair"), {
            "username": self.target.username, "password": "test-pass-123",
        }, format="json")
        self.assertEqual(login.status_code, 200, login.data)
        token = login.data["access"]
        request = APIRequestFactory().get(
            "/api/v1/accounts/me/", HTTP_AUTHORIZATION=f"Bearer {token}"
        )
        with self.assertRaises(AuthenticationFailed):
            SanctionAwareJWTAuthentication().authenticate(request)

        # The only authenticated route still available is the user's own appeal center.
        request = APIRequestFactory().get(
            "/api/v1/support/moderation/sanctions/appeals/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertIsNotNone(SanctionAwareJWTAuthentication().authenticate(request))

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        appeal = self.client.post(
            reverse("account-sanction-appeal-list-create"),
            {"sanction_id": str(sanction.public_id), "body": "با این محدودیت موافق نیستم و درخواست بررسی دوباره دارم."},
            format="json",
        )
        self.assertEqual(appeal.status_code, 201, appeal.data)
        self.assertTrue(AccountSanctionAppeal.objects.filter(sanction=sanction, appellant=self.target).exists())

        self.client.force_authenticate(self.manager_one_user)
        reviewed = self.client.patch(
            reverse("account-sanction-appeal-review", kwargs={"public_id": appeal.data["public_id"]}),
            {"outcome": AccountSanctionAppeal.Status.OVERTURNED, "review_note": "پس از بررسی مستقل، محدودیت لغو شد."},
            format="json",
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.data)
        sanction.refresh_from_db()
        self.assertEqual(sanction.status, AccountSanction.Status.REVOKED)
        self.assertTrue(AccountSanctionAuditLog.objects.filter(
            sanction=sanction, action="appeal_reviewed"
        ).exists())
        request = APIRequestFactory().get(
            "/api/v1/accounts/me/", HTTP_AUTHORIZATION=f"Bearer {token}"
        )
        self.assertIsNotNone(SanctionAwareJWTAuthentication().authenticate(request))

    def test_approved_sanction_notifies_target_with_reason_and_expiry(self):
        self.client.force_authenticate(self.manager_one_user)
        created = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.target.public_id),
            "kind": AccountSanction.Kind.TEMPORARY,
            "duration_hours": 3,
            "reason": "دریافت وجه از چند کاربر و خودداری مستند از تحویل کالا.",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        sanction = AccountSanction.objects.get(public_id=created.data["public_id"])
        self.client.force_authenticate(self.manager_two_user)
        approved = self.client.post(
            reverse("account-sanction-review", kwargs={"public_id": sanction.public_id}),
            {"decision": "approve", "review_note": "مدارک بررسی شد."}, format="json",
        )
        self.assertEqual(approved.status_code, 200, approved.data)
        notice = Notification.objects.get(
            recipient=self.target, target_type="account_sanction",
            target_id=str(sanction.public_id),
        )
        self.assertIn(sanction.reason, notice.body)
        self.assertIn("موقت", notice.body)
        self.assertIn("پایان محدودیت", notice.body)

        # A sanctioned user can still read their own notification and appeal details.
        target_token = str(RefreshToken.for_user(self.target).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {target_token}")
        inbox = self.client.get("/api/v1/notifications/")
        self.assertEqual(inbox.status_code, 200, inbox.data)
        self.assertTrue(any(item["public_id"] == str(notice.public_id) for item in inbox.data["results"]))
        appeal_center = self.client.get(reverse("account-sanction-appeal-list-create"))
        self.assertEqual(appeal_center.status_code, 200, appeal_center.data)
        self.assertEqual(appeal_center.data["active_sanctions"][0]["reason"], sanction.reason)

    def test_permanent_sanction_has_no_expiry_and_requires_reason(self):
        self.client.force_authenticate(self.manager_one_user)
        missing_reason = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.target.public_id),
            "kind": AccountSanction.Kind.PERMANENT,
            "reason": " ",
        }, format="json")
        self.assertEqual(missing_reason.status_code, 400)

        created = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.target.public_id),
            "kind": AccountSanction.Kind.PERMANENT,
            "reason": "تخلف جدی و مستند که نیازمند بررسی دو مدیر است.",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        sanction = AccountSanction.objects.get(public_id=created.data["public_id"])
        self.assertIsNone(sanction.expires_at)

    def test_active_platform_manager_cannot_be_sanctioned_through_user_flow(self):
        self.client.force_authenticate(self.manager_one_user)
        response = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.manager_two_user.public_id),
            "kind": AccountSanction.Kind.TEMPORARY,
            "duration_days": 1,
            "reason": "درخواست آزمایشی محدودسازی مدیر دوم.",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(AccountSanction.objects.count(), 0)

    def test_expired_temporary_sanction_no_longer_blocks_jwt_access(self):
        from datetime import timedelta
        from rest_framework.test import APIRequestFactory
        from rest_framework_simplejwt.tokens import RefreshToken
        from apps.accounts.authentication import SanctionAwareJWTAuthentication

        now = timezone.now()
        sanction = AccountSanction.objects.create(
            target_user=self.target,
            kind=AccountSanction.Kind.TEMPORARY,
            status=AccountSanction.Status.ACTIVE,
            reason="محدودیت آزمایشی منقضی‌شده برای بررسی انقضای خودکار.",
            starts_at=now - timedelta(days=3),
            expires_at=now - timedelta(days=1),
            requested_by=self.manager_one_user,
            approved_by=self.manager_two_user,
            approved_at=now - timedelta(days=3),
        )
        token = str(RefreshToken.for_user(self.target).access_token)
        request = APIRequestFactory().get(
            "/api/v1/accounts/me/", HTTP_AUTHORIZATION=f"Bearer {token}"
        )
        self.assertIsNotNone(SanctionAwareJWTAuthentication().authenticate(request))
        self.assertFalse(sanction.is_effective)

    def test_moderation_staff_can_request_bounded_minute_sanction_but_cannot_approve(self):
        staff = User.objects.create_user(username="moderation_staff_one", password="test-pass-123")
        self.client.force_authenticate(self.manager_one_user)
        grant = self.client.post(reverse("moderation-staff-access"), {
            "user_id": str(staff.public_id), "can_request_sanctions": True,
            "max_duration_minutes": 120,
        }, format="json")
        self.assertEqual(grant.status_code, 201, grant.data)
        self.assertTrue(ModerationStaffAuditLog.objects.filter(
            staff_user=staff, actor=self.manager_one_user, action="access_created"
        ).exists())

        self.client.force_authenticate(staff)
        created = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.target.public_id),
            "kind": AccountSanction.Kind.TEMPORARY, "duration_minutes": 45,
            "reason": "شواهد اولیه از دریافت وجه و عدم تحویل کالا ثبت شده است.",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        sanction = AccountSanction.objects.get(public_id=created.data["public_id"])
        self.assertEqual(sanction.status, AccountSanction.Status.PENDING)
        self.assertAlmostEqual((sanction.expires_at - sanction.starts_at).total_seconds(), 2700, delta=2)
        denied = self.client.post(reverse("account-sanction-review", kwargs={"public_id": sanction.public_id}),
                                  {"decision": "approve"}, format="json")
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(self.manager_two_user)
        approved = self.client.post(reverse("account-sanction-review", kwargs={"public_id": sanction.public_id}),
                                    {"decision": "approve"}, format="json")
        self.assertEqual(approved.status_code, 200, approved.data)
        sanction.refresh_from_db()
        self.assertEqual(sanction.status, AccountSanction.Status.ACTIVE)
        self.assertAlmostEqual((sanction.expires_at - sanction.starts_at).total_seconds(), 2700, delta=2)

    def test_moderation_staff_cannot_exceed_assigned_duration_or_request_permanent_ban(self):
        staff = User.objects.create_user(username="moderation_staff_limited", password="test-pass-123")
        ModerationStaffAccess.objects.create(user=staff, assigned_by=self.manager_one_user, max_duration_minutes=30)
        self.client.force_authenticate(staff)
        too_long = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.target.public_id), "kind": AccountSanction.Kind.TEMPORARY,
            "duration_hours": 1,
            "reason": "شواهد اولیه از رفتار فریبکارانه و آسیب به کاربران وجود دارد.",
        }, format="json")
        permanent = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.target.public_id), "kind": AccountSanction.Kind.PERMANENT,
            "reason": "تخلف جدی و مستند برای بررسی مدیران.",
        }, format="json")
        self.assertEqual(too_long.status_code, 403)
        self.assertEqual(permanent.status_code, 403)
        self.assertEqual(AccountSanction.objects.count(), 0)

    def test_only_platform_managers_can_grant_or_revoke_moderation_staff_access(self):
        staff = User.objects.create_user(username="moderation_staff_revoked", password="test-pass-123")
        self.client.force_authenticate(self.manager_one_user)
        grant = self.client.post(reverse("moderation-staff-access"), {
            "user_id": str(staff.public_id), "max_duration_minutes": 60,
        }, format="json")
        self.assertEqual(grant.status_code, 201)
        access = ModerationStaffAccess.objects.get(user=staff)
        self.client.force_authenticate(staff)
        denied = self.client.post(reverse("moderation-staff-access"), {"user_id": str(self.target.public_id)}, format="json")
        self.assertEqual(denied.status_code, 403)
        self.client.force_authenticate(self.manager_two_user)
        revoked = self.client.delete(reverse("moderation-staff-access-detail", kwargs={"public_id": access.public_id}))
        self.assertEqual(revoked.status_code, 200)
        access.refresh_from_db()
        self.assertFalse(access.is_active)
        self.assertTrue(ModerationStaffAuditLog.objects.filter(
            staff_user=staff, actor=self.manager_two_user, action="access_revoked"
        ).exists())

    def test_moderation_staff_audit_log_rejects_queryset_mutations(self):
        staff = User.objects.create_user(username="moderation_audit_staff", password="test-pass-123")
        event = ModerationStaffAuditLog.objects.create(
            staff_user=staff, actor=self.manager_one_user, action="access_created",
            metadata={"can_request_sanctions": True},
        )
        with self.assertRaises(ValueError):
            ModerationStaffAuditLog.objects.filter(pk=event.pk).update(metadata={"tampered": True})
        with self.assertRaises(ValueError):
            ModerationStaffAuditLog.objects.filter(pk=event.pk).delete()

    def test_sanction_audit_log_rejects_queryset_mutations(self):
        sanction = AccountSanction.objects.create(
            target_user=self.target,
            kind=AccountSanction.Kind.PERMANENT,
            status=AccountSanction.Status.PENDING,
            reason="درخواست ثبت‌شده برای آزمایش غیرقابل‌تغییر بودن سابقه.",
            starts_at=timezone.now(),
            requested_by=self.manager_one_user,
        )
        audit = AccountSanctionAuditLog.objects.create(
            sanction=sanction, actor=self.manager_one_user, action="requested"
        )
        with self.assertRaises(ValueError):
            AccountSanctionAuditLog.objects.filter(pk=audit.pk).update(metadata={"tampered": True})
        with self.assertRaises(ValueError):
            AccountSanctionAuditLog.objects.filter(pk=audit.pk).delete()


class AccountUserReportWorkflowTests(APITestCase):
    def setUp(self):
        self.reporter = User.objects.create_user(username="account_reporter", password="Strong-Password-928!")
        self.target = User.objects.create_user(username="account_report_target", password="Strong-Password-928!")
        self.manager_user = User.objects.create_user(username="account_report_manager", password="Strong-Password-928!")
        self.manager = PlatformManagerAccount.objects.create(
            user=self.manager_user, slot=PlatformManagerAccount.Slot.FIRST
        )

    def test_user_can_report_another_account_once_and_track_own_report(self):
        self.client.force_authenticate(self.reporter)
        endpoint = reverse("account-user-report-create")
        payload = {
            "target_user_id": str(self.target.public_id),
            "category": AccountUserReport.Category.FAKE_PROFILE,
            "reason": "این حساب از نام و تصویر شخص دیگری بدون اجازه استفاده می‌کند.",
        }
        created = self.client.post(endpoint, payload, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        duplicate = self.client.post(endpoint, payload, format="json")
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(AccountUserReport.objects.count(), 1)
        self.assertTrue(Notification.objects.filter(
            recipient=self.manager_user, target_type="account_user_report",
            target_id=created.data["public_id"],
        ).exists())

        mine = self.client.get(reverse("account-user-report-mine"))
        self.assertEqual(mine.status_code, 200, mine.data)
        self.assertEqual(mine.data["results"][0]["public_id"], created.data["public_id"])

    def test_user_cannot_report_self_or_access_manager_queue(self):
        self.client.force_authenticate(self.reporter)
        self_report = self.client.post(reverse("account-user-report-create"), {
            "target_user_id": str(self.reporter.public_id),
            "category": AccountUserReport.Category.OTHER,
            "reason": "این گزارش برای آزمایش ثبت شده است و نباید پذیرفته شود.",
        }, format="json")
        self.assertEqual(self_report.status_code, 400)
        forbidden = self.client.get(reverse("account-user-report-queue"))
        self.assertEqual(forbidden.status_code, 403)

    def test_manager_sees_risk_indicators_and_can_review_report(self):
        report = AccountUserReport.objects.create(
            reporter=self.reporter, target_user=self.target,
            category=AccountUserReport.Category.SCAM,
            reason="این حساب پس از دریافت وجه، کالا را ارسال نکرده است.",
        )
        self.client.force_authenticate(self.manager_user)
        queue = self.client.get(reverse("account-user-report-queue"))
        self.assertEqual(queue.status_code, 200, queue.data)
        item = queue.data["results"][0]
        self.assertEqual(item["public_id"], str(report.public_id))
        self.assertIn("risk_indicators", item)
        self.assertIn("phone_verified", item["target"])
        self.assertIn("warning", item["risk_indicators"])

        reviewed = self.client.patch(
            reverse("account-user-report-review", kwargs={"public_id": report.public_id}),
            {
                "outcome": AccountUserReport.Status.CONFIRMED,
                "review_note": "مدارک ارائه‌شده با اطلاعات پرونده تطبیق داده شد.",
            },
            format="json",
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.data)
        report.refresh_from_db()
        self.assertEqual(report.status, AccountUserReport.Status.CONFIRMED)
        self.assertTrue(Notification.objects.filter(
            recipient=self.reporter, target_type="account_user_report",
            target_id=str(report.public_id),
        ).exists())
        self.assertTrue(AccountUserReportAuditLog.objects.filter(
            report=report, action=AccountUserReportAuditLog.Action.REVIEWED
        ).exists())

    def test_manager_cannot_review_report_about_own_account(self):
        report = AccountUserReport.objects.create(
            reporter=self.reporter, target_user=self.manager_user,
            category=AccountUserReport.Category.IMPERSONATION,
            reason="این حساب از هویت فرد دیگری برای معرفی خود استفاده می‌کند.",
        )
        self.client.force_authenticate(self.manager_user)
        response = self.client.patch(
            reverse("account-user-report-review", kwargs={"public_id": report.public_id}),
            {
                "outcome": AccountUserReport.Status.DISMISSED,
                "review_note": "شواهد کافی برای تأیید تخلف در این گزارش وجود ندارد.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        report.refresh_from_db()
        self.assertEqual(report.status, AccountUserReport.Status.PENDING)

    def test_account_report_audit_is_append_only(self):
        report = AccountUserReport.objects.create(
            reporter=self.reporter, target_user=self.target,
            category=AccountUserReport.Category.OTHER,
            reason="این گزارش برای بررسی ثبت شده است و جزئیات تکمیلی دارد.",
        )
        event = AccountUserReportAuditLog.objects.create(
            report=report, actor=self.reporter,
            action=AccountUserReportAuditLog.Action.SUBMITTED,
        )
        with self.assertRaises(ValueError):
            AccountUserReportAuditLog.objects.filter(pk=event.pk).update(metadata={"tampered": True})
        with self.assertRaises(ValueError):
            AccountUserReportAuditLog.objects.filter(pk=event.pk).delete()


    def test_manager_cannot_review_report_submitted_by_themselves(self):
        report = AccountUserReport.objects.create(
            reporter=self.manager_user, target_user=self.target,
            category=AccountUserReport.Category.OTHER,
            reason="این گزارش را خود مدیر ثبت کرده و باید مدیر دیگری بررسی کند.",
        )
        self.client.force_authenticate(self.manager_user)
        response = self.client.patch(
            reverse("account-user-report-review", kwargs={"public_id": report.public_id}),
            {
                "outcome": AccountUserReport.Status.DISMISSED,
                "review_note": "شواهد کافی برای تأیید تخلف در این گزارش وجود ندارد.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        report.refresh_from_db()
        self.assertEqual(report.status, AccountUserReport.Status.PENDING)


    def test_sanction_request_can_reference_only_a_confirmed_report_for_same_account(self):
        report = AccountUserReport.objects.create(
            reporter=self.reporter, target_user=self.target,
            category=AccountUserReport.Category.SCAM,
            reason="این حساب پس از دریافت وجه، کالا را ارسال نکرده است.",
            status=AccountUserReport.Status.CONFIRMED,
        )
        self.client.force_authenticate(self.manager_user)
        created = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.target.public_id),
            "source_report_id": str(report.public_id),
            "kind": AccountSanction.Kind.TEMPORARY,
            "duration_minutes": 60,
            "reason": "گزارش تأییدشده و مدارک پیوست، درخواست محدودیت موقت را توجیه می‌کند.",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        sanction = AccountSanction.objects.get(public_id=created.data["public_id"])
        self.assertEqual(sanction.source_report_id, report.pk)
        self.assertEqual(created.data["source_report_id"], str(report.public_id))

    def test_sanction_request_rejects_pending_or_mismatched_report(self):
        other = User.objects.create_user(username="account_report_other_target", password="Strong-Password-928!")
        report = AccountUserReport.objects.create(
            reporter=self.reporter, target_user=self.target,
            category=AccountUserReport.Category.SCAM,
            reason="این حساب پس از دریافت وجه، کالا را ارسال نکرده است.",
            status=AccountUserReport.Status.PENDING,
        )
        self.client.force_authenticate(self.manager_user)
        pending = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(self.target.public_id),
            "source_report_id": str(report.public_id),
            "kind": AccountSanction.Kind.TEMPORARY,
            "duration_minutes": 60,
            "reason": "درخواست محدودیت موقت بر اساس گزارش در حال بررسی.",
        }, format="json")
        mismatched = self.client.post(reverse("account-sanction-list-create"), {
            "target_user_id": str(other.public_id),
            "source_report_id": str(report.public_id),
            "kind": AccountSanction.Kind.TEMPORARY,
            "duration_minutes": 60,
            "reason": "درخواست محدودیت موقت بر اساس گزارش مربوط به حساب دیگر.",
        }, format="json")
        self.assertEqual(pending.status_code, 400)
        self.assertEqual(mismatched.status_code, 400)
        self.assertEqual(AccountSanction.objects.count(), 0)


    def test_user_may_report_again_after_previous_case_is_closed(self):
        AccountUserReport.objects.create(
            reporter=self.reporter, target_user=self.target,
            category=AccountUserReport.Category.OTHER,
            reason="گزارش قبلی پس از بررسی به نتیجه نرسیده بود.",
            status=AccountUserReport.Status.DISMISSED,
        )
        self.client.force_authenticate(self.reporter)
        response = self.client.post(reverse("account-user-report-create"), {
            "target_user_id": str(self.target.public_id),
            "category": AccountUserReport.Category.SCAM,
            "reason": "این بار شواهد جدیدی از دریافت وجه و عدم تحویل کالا دارم.",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(
            AccountUserReport.objects.filter(
                reporter=self.reporter, target_user=self.target
            ).count(),
            2,
        )
