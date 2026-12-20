from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.test import APIClient

from apps.notifications.models import Notification
from apps.accounts.models import SecurityAuditEvent

from .models import (
    PlatformAdminAccount, PlatformEquityConfiguration,
    PlatformEquityHolding, PlatformEquityTransferRequest,
)
from .platform_equity import (
    initialize_platform_equity, submit_platform_equity_transfer,
    decide_platform_equity_transfer,
)

User = get_user_model()


class PlatformEquityGovernanceTests(TestCase):
    def setUp(self):
        self.first = User.objects.create_user(username="equity-admin-one", password="Strong-Password-928!")
        self.second = User.objects.create_user(username="equity-admin-two", password="Strong-Password-928!")
        self.recipient = User.objects.create_user(username="equity-recipient", password="Strong-Password-928!")
        PlatformAdminAccount.objects.create(user=self.first, slot=PlatformAdminAccount.Slot.FIRST, display_name="مدیر اول")
        PlatformAdminAccount.objects.create(user=self.second, slot=PlatformAdminAccount.Slot.SECOND, display_name="مدیر دوم")

        self.client = APIClient()

    def initialize(self):
        return initialize_platform_equity(actor=self.first, total_shares=10000, first_shares=6000, second_shares=4000)

    def test_initialization_is_one_time_and_requires_exact_total(self):
        with self.assertRaises(ValidationError):
            initialize_platform_equity(actor=self.first, total_shares=10000, first_shares=6000, second_shares=3000)
        self.initialize()
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.first).shares, 6000)
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.second).shares, 4000)
        with self.assertRaises(ValidationError):
            self.initialize()
        self.assertEqual(PlatformEquityConfiguration.objects.count(), 1)

    def test_transfer_requires_other_primary_admin_and_moves_shares_atomically(self):
        self.initialize()
        transfer = submit_platform_equity_transfer(
            actor=self.first, target_user_id=self.recipient.pk, shares=1500, note="انتقال آزمایشی"
        )
        with self.assertRaises(PermissionDenied):
            decide_platform_equity_transfer(actor=self.first, request_id=transfer.pk, decision="approved")
        decided = decide_platform_equity_transfer(
            actor=self.second, request_id=transfer.pk, decision="approved", note="تأیید مدیر دوم"
        )
        self.assertEqual(decided.status, PlatformEquityTransferRequest.Status.APPROVED)
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.first).shares, 4500)
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.recipient).shares, 1500)
        self.assertEqual(sum(PlatformEquityHolding.objects.values_list("shares", flat=True)), 10000)
        self.assertEqual(transfer.decisions.count(), 1)

    def test_rejection_does_not_change_any_share_balance(self):
        self.initialize()
        transfer = submit_platform_equity_transfer(
            actor=self.first, target_user_id=self.recipient.pk, shares=1000
        )
        decide_platform_equity_transfer(actor=self.second, request_id=transfer.pk, decision="rejected")
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.first).shares, 6000)
        self.assertFalse(PlatformEquityHolding.objects.filter(user=self.recipient).exists())

    def test_equity_initialization_audit_is_written_only_for_initialization(self):
        self.client.force_authenticate(self.first, token={"platform_admin_mfa": True})
        initialized = self.client.post(
            "/api/v1/marketplace/platform-admin/equity/initialize/",
            {"total_shares": 10000, "first_shares": 6000, "second_shares": 4000},
            format="json",
        )
        self.assertEqual(initialized.status_code, 201)
        self.assertEqual(
            SecurityAuditEvent.objects.filter(
                user=self.first,
                event_type=SecurityAuditEvent.EventType.EQUITY_INITIALIZED,
            ).count(),
            1,
        )
        overview = self.client.get("/api/v1/marketplace/platform-admin/equity/")
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(
            SecurityAuditEvent.objects.filter(
                user=self.first,
                event_type=SecurityAuditEvent.EventType.EQUITY_INITIALIZED,
            ).count(),
            1,
        )

    def test_transfer_api_notifies_other_admin_and_requester(self):
        self.initialize()
        self.client.force_authenticate(self.first, token={"platform_admin_mfa": True})
        created = self.client.post(
            "/api/v1/marketplace/platform-admin/equity/transfers/",
            {"target_user_id": self.recipient.pk, "shares": 500, "note": "آزمایش اعلان"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        transfer_id = created.data["id"]
        self.assertTrue(Notification.objects.filter(
            recipient=self.second, target_type="platform_equity_transfer",
            target_id=str(transfer_id),
        ).exists())

        self.client.force_authenticate(self.second, token={"platform_admin_mfa": True})
        decided = self.client.post(
            f"/api/v1/marketplace/platform-admin/equity/transfers/{transfer_id}/decision/",
            {"decision": "approved", "note": "تأیید شد"},
            format="json",
        )
        self.assertEqual(decided.status_code, 200)
        self.assertTrue(Notification.objects.filter(
            recipient=self.first, target_type="platform_equity_transfer",
            target_id=str(transfer_id),
        ).exists())
        self.assertTrue(SecurityAuditEvent.objects.filter(
            user=self.first, event_type=SecurityAuditEvent.EventType.EQUITY_TRANSFER_CREATED,
            details__target_id=transfer_id,
        ).exists())
        self.assertTrue(SecurityAuditEvent.objects.filter(
            user=self.second, event_type=SecurityAuditEvent.EventType.EQUITY_TRANSFER_DECIDED,
            details__target_id=transfer_id, details__decision="approved",
        ).exists())

    def test_pending_transfers_reserve_available_shares(self):
        self.initialize()
        submit_platform_equity_transfer(
            actor=self.first, target_user_id=self.recipient.pk, shares=4000
        )
        with self.assertRaises(ValidationError):
            submit_platform_equity_transfer(
                actor=self.first, target_user_id=self.recipient.pk, shares=3000
            )
        # The manager still owns 6,000 shares, but only 2,000 are unreserved.
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.first).shares, 6000)

    def test_insufficient_balance_is_rejected_before_request(self):
        self.initialize()
        with self.assertRaises(ValidationError):
            submit_platform_equity_transfer(
                actor=self.first, target_user_id=self.recipient.pk, shares=6001
            )

    def test_non_primary_user_cannot_initialize_or_transfer(self):
        with self.assertRaises(PermissionDenied):
            initialize_platform_equity(actor=self.recipient, total_shares=10000, first_shares=6000, second_shares=4000)

    def test_decided_equity_transfer_cannot_be_rewritten(self):
        self.initialize()
        transfer = submit_platform_equity_transfer(
            actor=self.first, target_user_id=self.recipient.pk, shares=250
        )
        decided = decide_platform_equity_transfer(
            actor=self.second, request_id=transfer.pk, decision="approved",
            note="تأیید اولیه",
        )
        decided.decision_note = "تغییر غیرمجاز سابقه"
        with self.assertRaisesRegex(RuntimeError, "cannot be rewritten"):
            decided.save()
