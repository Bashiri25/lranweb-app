from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import (
    PlatformAdminAccount, PlatformEquityConfiguration, PlatformEquityHolding,
    PlatformEquityInitializationProposal, PlatformEquityTransferRequest, PlatformEquityLedgerEntry,
)
from .equity_initialization import submit_equity_initialization_proposal, decide_equity_initialization_proposal
from .platform_equity import submit_platform_equity_transfer, decide_platform_equity_transfer

User = get_user_model()


class TwoAdminEquityLedgerTests(TestCase):
    def setUp(self):
        self.first = User.objects.create_user(username="ledger-admin-first", password="Test-pass-912!")
        self.second = User.objects.create_user(username="ledger-admin-second", password="Test-pass-913!")
        self.recipient = User.objects.create_user(username="ledger-recipient", password="Test-pass-914!")
        PlatformAdminAccount.objects.create(user=self.first, slot=PlatformAdminAccount.Slot.FIRST)
        PlatformAdminAccount.objects.create(user=self.second, slot=PlatformAdminAccount.Slot.SECOND)

    def initialize(self):
        proposal = submit_equity_initialization_proposal(
            actor=self.first, total_shares=10000, first_shares=7000, second_shares=3000
        )
        return decide_equity_initialization_proposal(
            actor=self.second, proposal_id=proposal.pk, decision="approved"
        )

    def test_exactly_two_primary_admins_must_exist(self):
        PlatformAdminAccount.objects.filter(user=self.second).update(is_active=False)
        with self.assertRaises(ValidationError):
            submit_equity_initialization_proposal(
                actor=self.first, total_shares=10000, first_shares=7000, second_shares=3000
            )

    def test_pending_proposal_prevents_second_proposal_from_either_admin(self):
        submit_equity_initialization_proposal(
            actor=self.first, total_shares=10000, first_shares=7000, second_shares=3000
        )
        with self.assertRaises(ValidationError):
            submit_equity_initialization_proposal(
                actor=self.second, total_shares=10000, first_shares=6000, second_shares=4000
            )

    def test_transfer_requires_other_primary_admin_approval(self):
        self.initialize()
        request = submit_platform_equity_transfer(
            actor=self.first, target_user_id=self.recipient.pk, shares=1200
        )
        with self.assertRaises(PermissionDenied):
            decide_platform_equity_transfer(actor=self.first, request_id=request.pk, decision="approved")
        result = decide_platform_equity_transfer(
            actor=self.second, request_id=request.pk, decision="approved", note="تأیید مدیر دوم"
        )
        self.assertEqual(result.status, PlatformEquityTransferRequest.Status.APPROVED)
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.first).shares, 5800)
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.recipient).shares, 1200)
        self.assertEqual(sum(PlatformEquityHolding.objects.values_list("shares", flat=True)), 10000)
        self.assertEqual(request.decisions.count(), 1)
        entries = list(PlatformEquityLedgerEntry.objects.filter(transfer=request).order_by("entry_type"))
        self.assertEqual(len(entries), 2)
        self.assertEqual(sum(item.shares_delta for item in entries), 0)
        self.assertEqual(PlatformEquityLedgerEntry.objects.filter(entry_type="initial_allocation").count(), 2)

    def test_rejected_transfer_does_not_change_balances(self):
        self.initialize()
        request = submit_platform_equity_transfer(
            actor=self.first, target_user_id=self.recipient.pk, shares=1200
        )
        decide_platform_equity_transfer(actor=self.second, request_id=request.pk, decision="rejected")
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.first).shares, 7000)
        self.assertFalse(PlatformEquityHolding.objects.filter(user=self.recipient).exists())

    def test_pending_requests_reserve_shares(self):
        self.initialize()
        submit_platform_equity_transfer(actor=self.first, target_user_id=self.recipient.pk, shares=5000)
        with self.assertRaises(ValidationError):
            submit_platform_equity_transfer(actor=self.first, target_user_id=self.recipient.pk, shares=2001)
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.first).shares, 7000)

    def test_share_ownership_does_not_grant_admin_access(self):
        self.initialize()
        request = submit_platform_equity_transfer(
            actor=self.first, target_user_id=self.recipient.pk, shares=1200
        )
        decide_platform_equity_transfer(
            actor=self.second, request_id=request.pk, decision="approved"
        )
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.recipient).shares, 1200)
        self.assertFalse(PlatformAdminAccount.objects.filter(user=self.recipient, is_active=True).exists())


    def test_ledger_reconciles_every_holder_after_transfer(self):
        self.initialize()
        request = submit_platform_equity_transfer(
            actor=self.first, target_user_id=self.recipient.pk, shares=1500
        )
        decide_platform_equity_transfer(actor=self.second, request_id=request.pk, decision="approved")
        for holding in PlatformEquityHolding.objects.all():
            ledger_total = sum(PlatformEquityLedgerEntry.objects.filter(
                holder=holding.user
            ).values_list("shares_delta", flat=True))
            self.assertEqual(ledger_total, holding.shares)

    def test_ledger_entries_are_immutable_and_cannot_be_deleted(self):
        self.initialize()
        entry = PlatformEquityLedgerEntry.objects.get(
            holder=self.first, entry_type="initial_allocation"
        )
        with self.assertRaises(RuntimeError):
            entry.delete()
        entry.note = "دستکاری"
        with self.assertRaises(RuntimeError):
            entry.save()
