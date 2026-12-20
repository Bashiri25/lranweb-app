from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from unittest.mock import patch

from .models import AIProvider, AIUsage
from apps.organization.models import Organization, OrganizationMember, InternalServiceUsage

User = get_user_model()


class AIExternalConsentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="ai-consent-user", password="StrongPass123!")
        self.provider = AIProvider.objects.create(
            code="test-provider", display_name="Test Provider",
            base_url="https://provider.invalid/v1", model_name="test-model", is_enabled=True,
        )
        self.url = "/api/v1/ai/request/"
        self.payload = {
            "feature": "idea_analysis",
            "prompt": "این یک متن آزمایشی برای تحلیل ایده است.",
            "privacy_level": "normal",
        }

    def test_guest_cannot_use_ai_endpoint(self):
        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(AIUsage.objects.count(), 0)

    @patch("apps.ai_gateway.views.call_compatible_provider")
    def test_external_provider_is_not_called_without_explicit_consent(self, provider_call):
        self.client.force_authenticate(self.user)
        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 403)
        provider_call.assert_not_called()
        usage = AIUsage.objects.get(user=self.user)
        self.assertEqual(usage.status, AIUsage.Status.BLOCKED)
        self.assertEqual(usage.error_code, "consent_required")

    @patch("apps.ai_gateway.views.call_compatible_provider", return_value="پاسخ آزمایشی")
    def test_normal_prompt_is_sent_only_after_explicit_consent(self, provider_call):
        self.client.force_authenticate(self.user)
        payload = {**self.payload, "allow_external_processing": True}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 200)
        provider_call.assert_called_once()
        self.assertEqual(response.data["answer"], "پاسخ آزمایشی")

    @patch("apps.ai_gateway.views.call_compatible_provider")
    def test_confidential_prompt_stays_blocked_even_with_consent(self, provider_call):
        self.client.force_authenticate(self.user)
        payload = {
            **self.payload,
            "privacy_level": "confidential",
            "allow_external_processing": True,
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 403)
        provider_call.assert_not_called()


    @patch("apps.ai_gateway.views.call_compatible_provider", return_value="پاسخ داخلی")
    def test_successful_ai_use_is_recorded_for_active_organization_member(self, provider_call):
        organization = Organization.objects.create(name="ایده‌آفرین", slug="ai-internal-usage")
        OrganizationMember.objects.create(
            organization=organization,
            user=self.user,
            member_type=OrganizationMember.MemberType.FOUNDER,
        )
        self.client.force_authenticate(self.user)
        payload = {**self.payload, "allow_external_processing": True}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 200)
        usage = InternalServiceUsage.objects.get(beneficiary=self.user)
        self.assertEqual(usage.service_code, "ai.idea_analysis")
        self.assertEqual(usage.reference, response.data["usage_id"])
        self.assertIsNone(usage.internal_cost)
        self.assertEqual(usage.charged_amount, 0)
