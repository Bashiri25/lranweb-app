
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from apps.ideas.models import Idea, IdeaStatus, Visibility
from .models import InvestmentProposal

User = get_user_model()

class SmallInvestmentProposalTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="founder", password="Strong-Password-928!")
        self.investor = User.objects.create_user(username="small-investor", password="Strong-Password-928!")
        self.idea = Idea.objects.create(
            owner=self.owner, title="ایده آزمایشی", summary="خلاصه ایده",
            description="شرح ایده", status=IdeaStatus.PUBLISHED,
            visibility=Visibility.PUBLIC, seeking_investment=True,
        )
        self.client.force_authenticate(self.investor)

    def test_accepts_small_positive_investment_amount(self):
        response = self.client.post("/api/v1/investments/proposals/", {
            "idea": self.idea.id, "amount": 1, "currency": "IRR",
            "terms": "پیشنهاد سرمایه‌گذاری خرد"
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["amount"], 1)

    def test_rejects_zero_amount(self):
        response = self.client.post("/api/v1/investments/proposals/", {
            "idea": self.idea.id, "amount": 0, "currency": "IRR"
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_rejects_ideas_not_seeking_investment(self):
        self.idea.seeking_investment = False
        self.idea.save(update_fields=["seeking_investment"])
        response = self.client.post("/api/v1/investments/proposals/", {
            "idea": self.idea.id, "amount": 1000, "currency": "IRR"
        }, format="json")
        self.assertEqual(response.status_code, 400)
