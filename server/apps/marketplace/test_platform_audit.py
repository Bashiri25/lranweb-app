from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import SecurityAuditEvent

from .models import PlatformAdminAccount, PlatformAdminGrant

User = get_user_model()


class PlatformSecurityAuditAPITests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="audit-primary", password="Strong-Password-928!")
        self.second_admin = User.objects.create_user(username="audit-secondary", password="Strong-Password-928!")
        self.staff = User.objects.create_user(username="audit-staff", password="Strong-Password-928!")
        PlatformAdminAccount.objects.create(user=self.admin, slot=PlatformAdminAccount.Slot.FIRST)
        PlatformAdminAccount.objects.create(user=self.second_admin, slot=PlatformAdminAccount.Slot.SECOND)
        PlatformAdminGrant.objects.create(
            user=self.staff,
            permission_code=PlatformAdminGrant.Permission.SUBMIT_COMMISSION,
            granted_by=self.admin,
        )
        self.client = APIClient()
        self.url = "/api/v1/marketplace/platform-admin/security/audit/"

    def test_requires_mfa_and_primary_admin_role(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(self.url).status_code, 403)

        self.client.force_authenticate(self.staff, token={"platform_admin_mfa": True})
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_primary_admin_can_filter_and_paginate_safe_audit_fields(self):
        SecurityAuditEvent.objects.create(
            user=self.admin,
            event_type=SecurityAuditEvent.EventType.LOGOUT,
            success=True,
            details={"target_type": "session", "target_id": "abc", "secret": "must-not-leak",\n                     "category": {"secret": "nested-must-not-leak"}, "priority": "P" * 500},
        )
        SecurityAuditEvent.objects.create(
            user=self.second_admin,
            event_type=SecurityAuditEvent.EventType.LOGOUT_ALL,
            success=True,
            details={"target_type": "sessions"},
        )
        self.client.force_authenticate(self.admin, token={"platform_admin_mfa": True})
        response = self.client.get(self.url + "?limit=1&offset=0&success=true")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["next_offset"], 1)
        filtered = self.client.get(self.url + "?event_type=logout")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.data["count"], 1)
        self.assertEqual(filtered.data["results"][0]["details"]["target_type"], "session")
        self.assertNotIn("secret", filtered.data["results"][0]["details"])\n        self.assertEqual(filtered.data["results"][0]["details"]["category"], None)\n        self.assertEqual(len(filtered.data["results"][0]["details"]["priority"]), 200)

    def test_rejects_invalid_pagination_and_event_filters(self):
        self.client.force_authenticate(self.admin, token={"platform_admin_mfa": True})
        self.assertEqual(self.client.get(self.url + "?limit=1000").status_code, 400)
        self.assertEqual(self.client.get(self.url + "?event_type=unknown").status_code, 400)
