from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import ExpertProfile, ServiceListing

User = get_user_model()


class GuestExpertDirectoryTests(APITestCase):
    def setUp(self):
        self.provider = User.objects.create_user(username="public-expert", password="Strong-pass-928!")
        ExpertProfile.objects.create(user=self.provider, headline="برنامه‌نویس وب")
        self.active_service = ServiceListing.objects.create(
            provider=self.provider, title="طراحی وب", description="خدمت عمومی",
            category="فناوری", status=ServiceListing.Status.ACTIVE,
        )
        self.draft_service = ServiceListing.objects.create(
            provider=self.provider, title="خدمت پیش‌نویس", description="خصوصی",
            category="فناوری", status=ServiceListing.Status.DRAFT,
        )

    def test_guest_can_browse_experts_and_active_services(self):
        experts = self.client.get("/api/v1/experts/profiles/")
        services = self.client.get("/api/v1/experts/services/")
        detail = self.client.get("/api/v1/experts/services/" + str(self.active_service.public_id) + "/")
        self.assertEqual(experts.status_code, 200)
        self.assertEqual(services.status_code, 200)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(services.data.get("results", services.data)), 1)

    def test_guest_cannot_view_draft_service_or_submit_service_request(self):
        detail = self.client.get("/api/v1/experts/services/" + str(self.draft_service.public_id) + "/")
        request = self.client.post("/api/v1/experts/requests/", {
            "listing": self.active_service.id, "message": "درخواست مهمان",
        }, format="json")
        self.assertEqual(detail.status_code, 404)
        self.assertEqual(request.status_code, 401)
