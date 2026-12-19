from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Idea, IdeaStatus

User = get_user_model()


class GuestIdeaAccessTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="guest-idea-owner", password="Strong-pass-928!"
        )
        self.idea = Idea.objects.create(
            owner=self.owner,
            title="ایده عمومی",
            summary="خلاصه عمومی",
            description="شرح عمومی ایده",
            status=IdeaStatus.PUBLISHED,
            visibility="public",
        )

    def test_guest_can_browse_and_open_public_ideas(self):
        listing = self.client.get("/api/v1/ideas/")
        detail = self.client.get("/api/v1/ideas/" + str(self.idea.public_id) + "/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["public_id"], str(self.idea.public_id))

    def test_guest_cannot_create_or_modify_ideas(self):
        create = self.client.post("/api/v1/ideas/", {
            "title": "ایده مهمان",
            "summary": "خلاصه",
            "description": "شرح",
        }, format="json")
        update = self.client.patch(
            "/api/v1/ideas/" + str(self.idea.public_id) + "/",
            {"title": "تغییر غیرمجاز"},
            format="json",
        )
        self.assertEqual(create.status_code, 401)
        self.assertEqual(update.status_code, 401)
        self.idea.refresh_from_db()
        self.assertEqual(self.idea.title, "ایده عمومی")
