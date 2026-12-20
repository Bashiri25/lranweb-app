from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Agreement, AgreementParty, AgreementTemplate

User = get_user_model()


class AgreementResponseTests(APITestCase):
    def setUp(self):
        self.creator = User.objects.create_user(username="agreement-creator", password="StrongPass123!")
        self.party = User.objects.create_user(username="agreement-party", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="agreement-outsider", password="StrongPass123!")
        self.template = AgreementTemplate.objects.create(
            title="NDA template",
            agreement_type=AgreementTemplate.Type.NDA,
            version=1,
            body="Confidentiality terms",
        )
        self.agreement = Agreement.objects.create(
            template=self.template,
            created_by=self.creator,
            title="NDA",
            body_snapshot=self.template.body,
            status=Agreement.Status.PENDING,
            expires_at=timezone.now() + timedelta(days=2),
        )
        AgreementParty.objects.create(
            agreement=self.agreement,
            user=self.creator,
            accepted_at=timezone.now(),
            signature_method="platform_ack",
        )
        self.party_record = AgreementParty.objects.create(
            agreement=self.agreement,
            user=self.party,
        )
        self.url = f"/api/v1/agreements/{self.agreement.public_id}/respond/"

    def test_party_can_accept_and_complete_agreement(self):
        self.client.force_authenticate(self.party)
        response = self.client.post(self.url, {"decision": "accept"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.party_record.refresh_from_db()
        self.agreement.refresh_from_db()
        self.assertIsNotNone(self.party_record.accepted_at)
        self.assertEqual(self.agreement.status, Agreement.Status.ACCEPTED)

    def test_decline_sets_agreement_declined(self):
        self.client.force_authenticate(self.party)
        response = self.client.post(self.url, {"decision": "decline"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.agreement.refresh_from_db()
        self.assertEqual(self.agreement.status, Agreement.Status.DECLINED)

    def test_outsider_cannot_respond(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.post(self.url, {"decision": "accept"}, format="json")
        self.assertEqual(response.status_code, 404)

    def test_party_cannot_respond_twice(self):
        self.client.force_authenticate(self.party)
        first = self.client.post(self.url, {"decision": "accept"}, format="json")
        second = self.client.post(self.url, {"decision": "accept"}, format="json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)

    def test_expired_agreement_is_persisted_as_expired(self):
        self.agreement.expires_at = timezone.now() - timedelta(seconds=1)
        self.agreement.save(update_fields=["expires_at"])
        self.client.force_authenticate(self.party)
        response = self.client.post(self.url, {"decision": "accept"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.agreement.refresh_from_db()
        self.assertEqual(self.agreement.status, Agreement.Status.EXPIRED)
        self.party_record.refresh_from_db()
        self.assertIsNone(self.party_record.accepted_at)
