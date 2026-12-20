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


class AuthenticatedServiceEnumerationTests(APITestCase):
    def setUp(self):
        self.provider = User.objects.create_user(username="private-service-owner", password="Strong-pass-928!")
        self.other = User.objects.create_user(username="private-service-outsider", password="Strong-pass-928!")
        self.private_service = ServiceListing.objects.create(
            provider=self.provider,
            title="خدمت محرمانه",
            description="این خدمت منتشر نشده است",
            category="فناوری",
            status=ServiceListing.Status.DRAFT,
        )
        self.active_service = ServiceListing.objects.create(
            provider=self.provider,
            title="خدمت عمومی",
            description="خدمت فعال",
            category="فناوری",
            status=ServiceListing.Status.ACTIVE,
        )

    def test_authenticated_non_owner_cannot_enumerate_private_service(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(
            f"/api/v1/experts/services/{self.private_service.public_id}/"
        )
        self.assertEqual(response.status_code, 404)

    def test_authenticated_non_owner_can_read_active_service_but_cannot_edit(self):
        self.client.force_authenticate(self.other)
        detail = self.client.get(
            f"/api/v1/experts/services/{self.active_service.public_id}/"
        )
        update = self.client.patch(
            f"/api/v1/experts/services/{self.active_service.public_id}/",
            {"title": "ویرایش غیرمجاز"},
            format="json",
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(update.status_code, 403)


class GuestServiceSearchPrivacyTests(APITestCase):
    def setUp(self):
        self.provider = User.objects.create_user(username="service-search-owner", password="Strong-pass-928!")
        ServiceListing.objects.create(
            provider=self.provider, title="خدمت عمومی جست‌وجو",
            description="قابل مشاهده", category="فناوری",
            status=ServiceListing.Status.ACTIVE,
        )
        self.private_service = ServiceListing.objects.create(
            provider=self.provider, title="خدمت محرمانه جست‌وجو",
            description="پیش‌نویس خصوصی", category="فناوری",
            status=ServiceListing.Status.DRAFT,
        )

    def test_guest_service_search_does_not_return_private_drafts(self):
        public = self.client.get("/api/v1/experts/services/?q=عمومی جست‌وجو")
        private = self.client.get("/api/v1/experts/services/?q=محرمانه جست‌وجو")
        self.assertEqual(public.status_code, 200)
        self.assertEqual(len(public.data.get("results", public.data)), 1)
        self.assertEqual(private.status_code, 200)
        self.assertEqual(len(private.data.get("results", private.data)), 0)



class PublicExpertProfilePrivacyTests(APITestCase):
    def setUp(self):
        self.expert_user = User.objects.create_user(
            username="privacy-expert",
            email="private.expert@example.test",
            phone_number="+989121234567",
            password="Strong-pass-928!",
        )
        self.profile = ExpertProfile.objects.create(
            user=self.expert_user,
            headline="متخصص عمومی",
            bio="شرح عمومی تخصص",
            city="کرج",
            is_available=True,
        )

    def test_guest_profile_directory_never_exposes_account_contact_fields(self):
        response = self.client.get("/api/v1/experts/profiles/")
        self.assertEqual(response.status_code, 200)
        profiles = response.data.get("results", response.data)
        self.assertEqual(len(profiles), 1)
        profile = profiles[0]
        self.assertEqual(profile["user_id"], str(self.expert_user.public_id))
        self.assertEqual(profile["display_name"], "privacy-expert")
        for private_field in ("email", "phone_number", "phone_verified", "password", "last_login"):
            self.assertNotIn(private_field, profile)

    def test_expert_profile_self_endpoint_requires_authentication(self):
        response = self.client.get("/api/v1/experts/profiles/me/")
        self.assertEqual(response.status_code, 401)

    def test_expert_profile_serializer_does_not_expose_contacts_to_other_members(self):
        outsider = User.objects.create_user(
            username="privacy-outsider", password="Strong-pass-928!"
        )
        self.client.force_authenticate(outsider)
        response = self.client.get("/api/v1/experts/profiles/")
        self.assertEqual(response.status_code, 200)
        profiles = response.data.get("results", response.data)
        profile = next(item for item in profiles if item["public_id"] == str(self.profile.public_id))
        self.assertNotIn("email", profile)
        self.assertNotIn("phone_number", profile)
