from django.contrib.auth import get_user_model
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.test import APITestCase

from .models import (
    PlatformAdminAccount, PlatformEquityConfiguration, PlatformEquityHolding,
    PlatformEquityInitializationProposal,
)
from .equity_initialization import (
    submit_equity_initialization_proposal, decide_equity_initialization_proposal,
)

User = get_user_model()


class EquityInitializationApprovalTests(APITestCase):
    def setUp(self):
        self.first = User.objects.create_user(username="equity-admin-one", password="Strong-pass-912!")
        self.second = User.objects.create_user(username="equity-admin-two", password="Strong-pass-913!")
        self.other = User.objects.create_user(username="equity-investor", password="Strong-pass-914!")
        PlatformAdminAccount.objects.create(user=self.first, slot=PlatformAdminAccount.Slot.FIRST)
        PlatformAdminAccount.objects.create(user=self.second, slot=PlatformAdminAccount.Slot.SECOND)

    def test_proposal_does_not_create_holdings_before_second_admin_approval(self):
        proposal = submit_equity_initialization_proposal(
            actor=self.first, total_shares=10000, first_shares=6000, second_shares=4000
        )
        self.assertEqual(proposal.status, PlatformEquityInitializationProposal.Status.PENDING)
        self.assertFalse(PlatformEquityConfiguration.objects.exists())
        self.assertFalse(PlatformEquityHolding.objects.exists())

    def test_requester_cannot_approve_own_proposal(self):
        proposal = submit_equity_initialization_proposal(
            actor=self.first, total_shares=10000, first_shares=6000, second_shares=4000
        )
        with self.assertRaises(PermissionDenied):
            decide_equity_initialization_proposal(
                actor=self.first, proposal_id=proposal.pk, decision="approved"
            )
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, PlatformEquityInitializationProposal.Status.PENDING)

    def test_second_admin_approval_initializes_exact_share_balances(self):
        proposal = submit_equity_initialization_proposal(
            actor=self.first, total_shares=10000, first_shares=6000, second_shares=4000
        )
        result = decide_equity_initialization_proposal(
            actor=self.second, proposal_id=proposal.pk, decision="approved"
        )
        self.assertEqual(result.status, PlatformEquityInitializationProposal.Status.APPROVED)
        config = PlatformEquityConfiguration.objects.get(singleton_key="platform")
        self.assertEqual(config.total_shares, 10000)
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.first).shares, 6000)
        self.assertEqual(PlatformEquityHolding.objects.get(user=self.second).shares, 4000)

    def test_rejection_does_not_initialize_register(self):
        proposal = submit_equity_initialization_proposal(
            actor=self.first, total_shares=10000, first_shares=6000, second_shares=4000
        )
        result = decide_equity_initialization_proposal(
            actor=self.second, proposal_id=proposal.pk, decision="rejected", note="نیازمند اصلاح"
        )
        self.assertEqual(result.status, PlatformEquityInitializationProposal.Status.REJECTED)
        self.assertFalse(PlatformEquityConfiguration.objects.exists())
        self.assertFalse(PlatformEquityHolding.objects.exists())

    def test_non_admin_cannot_submit_or_decide(self):
        with self.assertRaises(PermissionDenied):
            submit_equity_initialization_proposal(
                actor=self.other, total_shares=10000, first_shares=6000, second_shares=4000
            )

    def test_share_totals_must_reconcile(self):
        with self.assertRaises(ValidationError):
            submit_equity_initialization_proposal(
                actor=self.first, total_shares=10000, first_shares=6000, second_shares=3000
            )

    def test_only_one_pending_proposal_is_allowed(self):
        submit_equity_initialization_proposal(
            actor=self.first, total_shares=10000, first_shares=6000, second_shares=4000
        )
        with self.assertRaises(ValidationError):
            submit_equity_initialization_proposal(
                actor=self.second, total_shares=10000, first_shares=5000, second_shares=5000
            )


    def test_rejects_fractional_share_counts_instead_of_truncating(self):
        with self.assertRaises(ValidationError):
            submit_equity_initialization_proposal(
                actor=self.first, total_shares=10000.5,
                first_shares=6000, second_shares=4000,
            )

    def test_rejects_boolean_share_counts(self):
        with self.assertRaises(ValidationError):
            submit_equity_initialization_proposal(
                actor=self.first, total_shares=True,
                first_shares=6000, second_shares=4000,
            )

    def test_accepts_digit_strings_without_float_coercion(self):
        proposal = submit_equity_initialization_proposal(
            actor=self.first, total_shares="10000",
            first_shares="6000", second_shares="4000",
        )
        self.assertEqual(proposal.total_shares, 10000)
        self.assertEqual(proposal.first_shares, 6000)
        self.assertEqual(proposal.second_shares, 4000)
