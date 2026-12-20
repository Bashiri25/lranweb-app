from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import AgreementTemplate, Agreement

User = get_user_model()


class GuestAgreementTemplateTests(APITestCase):
    def setUp(self):
        self.template = AgreementTemplate.objects.create(
            title="قالب همکاری عمومی",
            agreement_type=AgreementTemplate.Type.COLLABORATION,
            version=1,
            body="متن نمونه توافق",
            is_active=True,
        )
        self.inactive = AgreementTemplate.objects.create(
            title="قالب غیرفعال",
            agreement_type=AgreementTemplate.Type.OTHER,
            version=1,
            body="نباید نمایش داده شود",
            is_active=False,
        )

    def test_guest_can_view_active_templates_only(self):
        response = self.client.get("/api/v1/agreements/templates/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data.get("results", response.data)), 1)
        results = response.data.get("results", response.data)
        self.assertEqual(results[0]["id"], self.template.id)

    def test_guest_cannot_create_or_list_private_agreements(self):
        response = self.client.get("/api/v1/agreements/")
        create = self.client.post("/api/v1/agreements/", {
            "title": "توافق مهمان", "template": self.template.id,
            "party_ids": [],
        }, format="json")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(create.status_code, 401)
        self.assertEqual(Agreement.objects.count(), 0)
