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
        existing = self.client.post(url, {"action": "reject"}, format="json")
        missing = self.client.post(
            "/api/v1/investments/proposals/00000000-0000-0000-0000-000000000001/transition/",
            {"action": "reject"}, format="json"
        )
        self.assertEqual(existing.status_code, 404)
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(existing.data, missing.data)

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


class GuestInvestmentAccessTests(APITestCase):
    def test_guest_cannot_submit_an_investment_proposal(self):
        response = self.client.post("/api/v1/investments/proposals/", {
            "idea": 1,
            "amount": 1000,
            "currency": "IRR",
            "terms": "پیشنهاد مهمان",
        }, format="json")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(InvestmentProposal.objects.count(), 0)


class InvestmentCampaignPrivacyTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="campaign-owner", password="Strong-Password-928!"
        )
        self.outsider = User.objects.create_user(
            username="campaign-outsider", password="Strong-Password-928!"
        )
        self.idea = Idea.objects.create(
            owner=self.owner, title="ایده کمپین", summary="خلاصه",
            description="شرح", status=IdeaStatus.PUBLISHED,
            visibility=Visibility.PUBLIC, seeking_investment=True,
        )
        self.campaign = InvestmentCampaign.objects.create(
            idea=self.idea, target_amount=100000,
            minimum_contribution=1000, is_active=False,
        )
        self.url = f"/api/v1/investments/campaigns/{self.idea.public_id}/"

    def test_inactive_campaign_is_hidden_from_non_owner(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)

    def test_owner_can_still_view_own_inactive_campaign(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["is_active"])
