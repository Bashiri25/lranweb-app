from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.notifications.models import Notification
from apps.accounts.models import SecurityAuditEvent

from apps.marketplace.models import (
    PlatformAdminAccount, PlatformAdminGrant, PlatformEmployeeRequest,
    PlatformEmployeeRequestDecision,
)

User = get_user_model()


class PlatformEmployeeRequestTests(TestCase):
    def setUp(self):
        self.employee = User.objects.create_user(
            username="platform-employee", password="Strong-Password-928!"
        )
        self.admin = User.objects.create_user(
            username="primary-admin", password="Strong-Password-928!"
        )
        self.other = User.objects.create_user(
            username="unrelated-user", password="Strong-Password-928!"
        )
        self.second_admin = User.objects.create_user(
            username="second-primary-admin", password="Strong-Password-928!"
        )
        PlatformAdminAccount.objects.create(
            user=self.admin, slot=PlatformAdminAccount.Slot.FIRST
        )
        PlatformAdminAccount.objects.create(
            user=self.second_admin, slot=PlatformAdminAccount.Slot.SECOND
        )
        PlatformAdminGrant.objects.create(
            user=self.employee,
            permission_code=PlatformAdminGrant.Permission.SUBMIT_EMPLOYEE_REQUEST,
            granted_by=self.admin,
        )
        self.client = APIClient()
        self.list_url = "/api/v1/marketplace/platform-admin/employee-requests/"

    def test_employee_can_submit_and_only_see_own_requests(self):
        self.client.force_authenticate(self.employee)
        response = self.client.post(self.list_url, {
            "category": "work",
            "subject": "درخواست تجهیزات",
            "body": "برای انجام وظایف به تجهیزات نیاز دارم.",
            "priority": "normal",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(PlatformEmployeeRequest.objects.count(), 1)
        self.assertEqual(self.client.get(self.list_url).data[0]["subject"], "درخواست تجهیزات")
        public_id = response.data["public_id"]
        self.assertEqual(
            Notification.objects.filter(
                target_type="platform_employee_request", target_id=public_id,
                recipient__in=[self.admin, self.second_admin],
            ).count(),
            2,
        )
        self.assertTrue(SecurityAuditEvent.objects.filter(
            user=self.employee,
            event_type=SecurityAuditEvent.EventType.EMPLOYEE_REQUEST_SUBMITTED,
            details__target_id=public_id,
        ).exists())

        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(self.list_url).status_code, 403)
        self.client.force_authenticate(self.admin, token={"platform_admin_mfa": True})
        self.assertEqual(len(self.client.get(self.list_url).data), 1)

        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.list_url).data, [])

    def test_user_without_grant_cannot_submit(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(self.list_url, {
            "category": "work", "subject": "درخواست", "body": "شرح"
        }, format="json")
        self.assertEqual(response.status_code, 403)

    def test_only_primary_admin_can_decide_and_decision_is_audited(self):
        item = PlatformEmployeeRequest.objects.create(
            submitted_by=self.employee, category="work",
            subject="درخواست", body="شرح درخواست",
        )
        self.client.force_authenticate(self.other)
        denied = self.client.post(
            f"{self.list_url}{item.public_id}/decision/",
            {"decision": "approved"}, format="json"
        )
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(self.admin)
        no_mfa = self.client.post(
            f"{self.list_url}{item.public_id}/decision/",
            {"decision": "approved"}, format="json"
        )
        self.assertEqual(no_mfa.status_code, 403)
        self.client.force_authenticate(self.admin, token={"platform_admin_mfa": True})
        approved = self.client.post(
            f"{self.list_url}{item.public_id}/decision/",
            {"decision": "approved", "resolution": "تأیید شد."}, format="json"
        )
        self.assertEqual(approved.status_code, 200)
        item.refresh_from_db()
        self.assertEqual(item.status, PlatformEmployeeRequest.Status.APPROVED)
        self.assertEqual(
            PlatformEmployeeRequestDecision.objects.filter(request=item).count(), 1
        )
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.employee, target_type="platform_employee_request",
                target_id=str(item.public_id),
            ).count(),
            1,
        )
        self.assertTrue(SecurityAuditEvent.objects.filter(
            user=self.admin,
            event_type=SecurityAuditEvent.EventType.EMPLOYEE_REQUEST_DECIDED,
            details__target_id=str(item.public_id), details__decision="approved",
        ).exists())

    def test_rejection_requires_reason_and_submitter_cannot_review_own_request(self):
        item = PlatformEmployeeRequest.objects.create(
            submitted_by=self.admin, category="work",
            subject="درخواست مدیر", body="شرح درخواست",
        )
        self.client.force_authenticate(self.admin, token={"platform_admin_mfa": True})
        response = self.client.post(
            f"{self.list_url}{item.public_id}/decision/",
            {"decision": "rejected", "resolution": "نامناسب است."}, format="json"
        )
        self.assertEqual(response.status_code, 403)

        other_item = PlatformEmployeeRequest.objects.create(
            submitted_by=self.employee, category="work",
            subject="درخواست کارمند", body="شرح درخواست",
        )
        self.client.force_authenticate(self.admin, token={"platform_admin_mfa": True})
        response = self.client.post(
            f"{self.list_url}{other_item.public_id}/decision/",
            {"decision": "rejected"}, format="json"
        )
        self.assertEqual(response.status_code, 400)
