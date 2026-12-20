from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from apps.ideas.models import Idea, IdeaStatus, Visibility
from .models import InvestmentProposal, InvestmentCampaign, InvestmentProposalEvent, EquityHolder

User = get_user_model()


class SmallInvestmentProposalTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="founder", password="Strong-Password-928!")
        self.investor = User.objects.create_user(username="small-investor", password="Strong-Password-928!")
        self.idea = Idea.objects.create(owner=self.owner, title="ایده آزمایشی", summary="خلاصه ایده",
            description="شرح ایده", status=IdeaStatus.PUBLISHED, visibility=Visibility.PUBLIC,
            seeking_investment=True)
        self.client.force_authenticate(self.investor)

    def test_accepts_small_positive_investment_amount(self):
        response = self.client.post("/api/v1/investments/proposals/", {
            "idea": self.idea.id, "amount": 1, "currency": "IRR", "terms": "پیشنهاد خرد"
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["amount"], 1)

    def test_rejects_zero_amount(self):
        response = self.client.post("/api/v1/investments/proposals/", {
            "idea": self.idea.id, "amount": 0, "currency": "IRR"
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_rejects_non_irr_currency(self):
        response = self.client.post("/api/v1/investments/proposals/", {
            "idea": self.idea.id, "amount": 1000, "currency": "USD"
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_rejects_ideas_not_seeking_investment(self):
        self.idea.seeking_investment = False
        self.idea.save(update_fields=["seeking_investment"])
        response = self.client.post("/api/v1/investments/proposals/", {
            "idea": self.idea.id, "amount": 1000, "currency": "IRR"
        }, format="json")
        self.assertEqual(response.status_code, 400)


class InvestmentProposalTransitionTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="transition-owner", password="Strong-Password-928!")
        self.investor = User.objects.create_user(username="transition-investor", password="Strong-Password-928!")
        self.other = User.objects.create_user(username="transition-other", password="Strong-Password-928!")
        self.idea = Idea.objects.create(owner=self.owner, title="ایده وضعیت", summary="خلاصه",
            description="شرح", status=IdeaStatus.PUBLISHED, visibility=Visibility.PUBLIC,
            seeking_investment=True)
        self.proposal = InvestmentProposal.objects.create(idea=self.idea, proposer=self.investor,
            amount=1000, status=InvestmentProposal.Status.SUBMITTED)

    def test_owner_can_review_and_accept(self):
        self.client.force_authenticate(self.owner)
        url = "/api/v1/investments/proposals/" + str(self.proposal.public_id) + "/transition/"
        self.assertEqual(self.client.post(url, {"action": "review"}, format="json").status_code, 200)
        response = self.client.post(url, {"action": "accept"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["proposal"]["status"], "accepted")
        self.assertEqual(InvestmentProposalEvent.objects.filter(proposal=self.proposal).count(), 2)

    def test_unrelated_user_cannot_change_proposal(self):
        self.client.force_authenticate(self.other)
        url = "/api/v1/investments/proposals/" + str(self.proposal.public_id) + "/transition/"
        self.assertEqual(self.client.post(url, {"action": "reject"}, format="json").status_code, 403)

    def test_investor_can_withdraw_own_proposal(self):
        self.client.force_authenticate(self.investor)
        url = "/api/v1/investments/proposals/" + str(self.proposal.public_id) + "/transition/"
        response = self.client.post(url, {"action": "withdraw"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["proposal"]["status"], "withdrawn")


class EquityLedgerTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="equity-owner", password="Strong-Password-928!")
        self.holder = User.objects.create_user(username="equity-holder", password="Strong-Password-928!")
        self.idea = Idea.objects.create(owner=self.owner, title="ایده سهام", summary="خلاصه",
            description="شرح", status=IdeaStatus.PUBLISHED, visibility=Visibility.PUBLIC)
        self.client.force_authenticate(self.owner)

    def test_list_returns_only_latest_snapshot_per_holder(self):
        EquityHolder.objects.create(idea=self.idea, holder=self.holder, shares=10, recorded_by=self.owner)
        EquityHolder.objects.create(idea=self.idea, holder=self.holder, shares=15, recorded_by=self.owner)
        response = self.client.get("/api/v1/investments/equity/holders/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["shares"], 15)

    def test_equity_change_rejects_negative_total(self):
        response = self.client.post("/api/v1/investments/equity/changes/", {
            "idea": self.idea.id, "holder": self.holder.id, "change_amount": -1, "reason": "آزمایش"
        }, format="json")
        self.assertEqual(response.status_code, 400)


class InvestmentProposalEventPrivacyTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="event-owner", password="Strong-Password-928!")
        self.investor = User.objects.create_user(username="event-investor", password="Strong-Password-928!")
        self.other = User.objects.create_user(username="event-outsider", password="Strong-Password-928!")
        self.idea = Idea.objects.create(owner=self.owner, title="ایده رویداد", summary="خلاصه",
            description="شرح", status=IdeaStatus.PUBLISHED, visibility=Visibility.PUBLIC)
        self.proposal = InvestmentProposal.objects.create(
            idea=self.idea, proposer=self.investor, amount=1000,
            status=InvestmentProposal.Status.SUBMITTED
        )
        InvestmentProposalEvent.objects.create(
            proposal=self.proposal, actor=self.owner,
            from_status=InvestmentProposal.Status.SUBMITTED,
            to_status=InvestmentProposal.Status.UNDER_REVIEW, note="بررسی"
        )
        self.url = "/api/v1/investments/proposals/" + str(self.proposal.public_id) + "/events/"

    def test_investor_can_read_own_proposal_events(self):
        self.client.force_authenticate(self.investor)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

    def test_idea_owner_can_read_proposal_events(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_unrelated_user_cannot_discover_proposal_events(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)


class InvestmentProposalEditPermissionTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="edit-owner", password="Strong-Password-928!")
        self.investor = User.objects.create_user(username="edit-investor", password="Strong-Password-928!")
        self.idea = Idea.objects.create(owner=self.owner, title="ایده ویرایش", summary="خلاصه",
            description="شرح", status=IdeaStatus.PUBLISHED, visibility=Visibility.PUBLIC,
            seeking_investment=True)
        self.proposal = InvestmentProposal.objects.create(
            idea=self.idea, proposer=self.investor, amount=1000,
            status=InvestmentProposal.Status.SUBMITTED
        )
        self.url = "/api/v1/investments/proposals/" + str(self.proposal.public_id) + "/"

    def test_owner_cannot_edit_investor_proposal(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(self.url, {"amount": 500}, format="json")
        self.assertEqual(response.status_code, 403)
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.amount, 1000)

    def test_investor_cannot_edit_submitted_proposal(self):
        self.client.force_authenticate(self.investor)
        response = self.client.patch(self.url, {"amount": 500}, format="json")
        self.assertEqual(response.status_code, 400)
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.amount, 1000)


class EquityTransferWorkflowTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="transfer-owner", password="Strong-Password-928!")
        self.sender = User.objects.create_user(username="transfer-sender", password="Strong-Password-928!")
        self.receiver = User.objects.create_user(username="transfer-receiver", password="Strong-Password-928!")
        self.idea = Idea.objects.create(owner=self.owner, title="ایده انتقال", summary="خلاصه",
            description="شرح", status=IdeaStatus.PUBLISHED, visibility=Visibility.PUBLIC)
        EquityHolder.objects.create(idea=self.idea, holder=self.sender, shares=100,
                                    recorded_by=self.owner)
        self.create_url = "/api/v1/investments/equity/transfers/"

    def create_transfer(self):
        self.client.force_authenticate(self.sender)
        response = self.client.post(self.create_url, {
            "idea": self.idea.id, "to_holder": self.receiver.id, "shares": 30, "note": "انتقال"
        }, format="json")
        self.assertEqual(response.status_code, 201)
        return response.data["public_id"]

    def test_requires_recipient_and_owner_approval_before_moving_shares(self):
        transfer_id = self.create_transfer()
        respond_url = self.create_url + transfer_id + "/respond/"
        self.client.force_authenticate(self.receiver)
        self.assertEqual(self.client.post(respond_url, {"action": "approve"}, format="json").data["status"], "pending")
        self.assertEqual(EquityHolder.objects.filter(idea=self.idea, holder=self.sender).order_by("-recorded_at").first().shares, 100)
        self.client.force_authenticate(self.owner)
        response = self.client.post(respond_url, {"action": "approve"}, format="json")
        self.assertEqual(response.data["status"], "completed")
        self.assertEqual(EquityHolder.objects.filter(idea=self.idea, holder=self.sender).order_by("-recorded_at").first().shares, 70)
        self.assertEqual(EquityHolder.objects.filter(idea=self.idea, holder=self.receiver).order_by("-recorded_at").first().shares, 30)

    def test_unrelated_user_cannot_approve_transfer(self):
        transfer_id = self.create_transfer()
        stranger = User.objects.create_user(username="transfer-stranger", password="Strong-Password-928!")
        self.client.force_authenticate(stranger)
        response = self.client.post(self.create_url + transfer_id + "/respond/", {"action": "approve"}, format="json")
        self.assertEqual(response.status_code, 403)


    def test_sender_can_cancel_pending_transfer_without_changing_shares(self):
        transfer_id = self.create_transfer()
        self.client.force_authenticate(self.sender)
        response = self.client.post(self.create_url + transfer_id + "/respond/", {"action": "cancel"}, format="json")
        self.assertEqual(response.data["status"], "cancelled")
        latest = EquityHolder.objects.filter(idea=self.idea, holder=self.sender).order_by("-recorded_at").first()
        self.assertEqual(latest.shares, 100)

    def test_receiver_cannot_cancel_sender_transfer(self):
        transfer_id = self.create_transfer()
        self.client.force_authenticate(self.receiver)
        response = self.client.post(self.create_url + transfer_id + "/respond/", {"action": "cancel"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_rejecting_transfer_does_not_change_share_balances(self):
        transfer_id = self.create_transfer()
        self.client.force_authenticate(self.receiver)
        response = self.client.post(self.create_url + transfer_id + "/respond/", {"action": "reject"}, format="json")
        self.assertEqual(response.data["status"], "rejected")
        self.assertEqual(EquityHolder.objects.filter(idea=self.idea, holder=self.sender).order_by("-recorded_at").first().shares, 100)
