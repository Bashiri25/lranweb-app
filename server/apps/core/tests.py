from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.ideas.models import Idea, IdeaStatus
from apps.teams.models import Team
from apps.experts.models import ExpertProfile, ServiceListing
from apps.marketplace.models import Product, SellerProfile
from apps.messaging.models import CommunityGroup, Conversation

User = get_user_model()


class GlobalSearchPrivacyTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="global-search-owner", password="Strong-pass-928!"
        )
        self.public_idea = Idea.objects.create(
            owner=self.owner, title="privacyprobe public idea",
            summary="public summary", description="public description",
            status=IdeaStatus.PUBLISHED, visibility="public",
        )
        self.private_idea = Idea.objects.create(
            owner=self.owner, title="privacyprobe private draft",
            summary="private summary", description="private description",
            status=IdeaStatus.DRAFT, visibility="private",
        )
        self.public_team = Team.objects.create(
            idea=self.public_idea, owner=self.owner,
            title="privacyprobe public team", is_open=True,
        )
        self.private_team = Team.objects.create(
            idea=self.private_idea, owner=self.owner,
            title="privacyprobe hidden team", is_open=True,
        )
        self.expert = ExpertProfile.objects.create(
            user=self.owner, headline="privacyprobe public expert",
            bio="public expert profile", is_available=True,
        )
        self.active_service = ServiceListing.objects.create(
            provider=self.owner, title="privacyprobe active service",
            description="public service", category="technology",
            status=ServiceListing.Status.ACTIVE,
        )
        self.draft_service = ServiceListing.objects.create(
            provider=self.owner, title="privacyprobe hidden service",
            description="private service", category="technology",
            status=ServiceListing.Status.DRAFT,
        )
        self.seller = SellerProfile.objects.create(
            user=self.owner, store_name="privacyprobe public store", is_active=True,
        )
        self.active_product = Product.objects.create(
            seller=self.seller, title="privacyprobe active product",
            description="public product", category="technology",
            price_amount=1000, stock_quantity=5, status=Product.Status.ACTIVE,
        )
        self.draft_product = Product.objects.create(
            seller=self.seller, title="privacyprobe hidden product",
            description="private product", category="technology",
            price_amount=1000, stock_quantity=5, status=Product.Status.DRAFT,
        )
        conversation = Conversation.objects.create(
            created_by=self.owner, title="privacyprobe public group",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.public_group = CommunityGroup.objects.create(
            conversation=conversation, description="public group description",
            group_type=CommunityGroup.GroupType.TOPIC, is_active=True,
        )

    def test_guest_global_search_returns_only_public_content(self):
        response = self.client.get("/api/v1/search/?q=privacyprobe")
        self.assertEqual(response.status_code, 200)
        found = {(item["type"], item["public_id"]) for item in response.data["results"]}
        self.assertIn(("idea", str(self.public_idea.public_id)), found)
        self.assertIn(("team", str(self.public_team.public_id)), found)
        self.assertIn(("expert", str(self.expert.public_id)), found)
        self.assertIn(("service", str(self.active_service.public_id)), found)
        self.assertIn(("product", str(self.active_product.public_id)), found)
        self.assertIn(("group", str(self.public_group.conversation.public_id)), found)
        self.assertNotIn(("idea", str(self.private_idea.public_id)), found)
        self.assertNotIn(("team", str(self.private_team.public_id)), found)
        self.assertNotIn(("service", str(self.draft_service.public_id)), found)
        self.assertNotIn(("product", str(self.draft_product.public_id)), found)

    def test_authenticated_non_owner_search_cannot_discover_private_idea_team(self):
        outsider = User.objects.create_user(
            username="global-search-outsider", password="Strong-pass-928!"
        )
        self.client.force_authenticate(outsider)
        response = self.client.get("/api/v1/search/?q=privacyprobe&type=teams")
        self.assertEqual(response.status_code, 200)
        returned_ids = {item["public_id"] for item in response.data["results"]}
        self.assertNotIn(str(self.private_team.public_id), returned_ids)
        self.assertIn(str(self.public_team.public_id), returned_ids)



    def test_guest_expert_search_metadata_contains_only_public_profile_fields(self):
        self.owner.email = "hidden.owner@example.test"
        self.owner.phone_number = "+989121234567"
        self.owner.save(update_fields=["email", "phone_number"])
        response = self.client.get("/api/v1/search/?q=privacyprobe&type=experts")
        self.assertEqual(response.status_code, 200)
        expert_result = next(
            item for item in response.data["results"]
            if item["public_id"] == str(self.expert.public_id)
        )
        self.assertEqual(
            set(expert_result["metadata"]),
            {"display_name", "city", "skills"},
        )
        serialized = str(expert_result)
        self.assertNotIn("hidden.owner@example.test", serialized)
        self.assertNotIn("+989121234567", serialized)

    def test_search_rejects_short_queries_and_invalid_limits(self):
        short = self.client.get("/api/v1/search/?q=x")
        invalid_limit = self.client.get("/api/v1/search/?q=privacyprobe&limit=100")
        self.assertEqual(short.status_code, 400)
        self.assertEqual(invalid_limit.status_code, 400)

    def test_search_can_filter_by_type(self):
        response = self.client.get("/api/v1/search/?q=privacyprobe&type=ideas")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(all(item["type"] == "idea" for item in response.data["results"]))
