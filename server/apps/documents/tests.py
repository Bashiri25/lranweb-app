from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from .models import SecureDocument, DocumentAccess
from .permissions import can_access_document

User = get_user_model()

class DocumentAccessExpiryTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="doc-owner", password="StrongPass123!")
        self.reader = User.objects.create_user(username="doc-reader", password="StrongPass123!")
        self.document = SecureDocument.objects.create(owner=self.owner, title="Private", classification="limited")
    def test_expired_grant_does_not_allow_access(self):
        DocumentAccess.objects.create(document=self.document, user=self.reader, granted_by=self.owner,
            expires_at=timezone.now() - timedelta(minutes=1))
        self.assertFalse(can_access_document(self.reader, self.document))
    def test_active_grant_allows_access(self):
        DocumentAccess.objects.create(document=self.document, user=self.reader, granted_by=self.owner,
            expires_at=timezone.now() + timedelta(minutes=10))
        self.assertTrue(can_access_document(self.reader, self.document))
    def test_revoked_grant_does_not_allow_access(self):
        DocumentAccess.objects.create(document=self.document, user=self.reader, granted_by=self.owner,
            revoked_at=timezone.now())
        self.assertFalse(can_access_document(self.reader, self.document))

class DocumentListPrivacyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="file-owner", password="StrongPass123!")
        self.reader = User.objects.create_user(username="file-reader", password="StrongPass123!")
        self.document = SecureDocument.objects.create(owner=self.owner, title="Limited", classification="limited")
        self.client = APIClient()
    def test_unshared_document_is_not_in_list(self):
        self.client.force_authenticate(self.reader)
        response = self.client.get("/api/v1/documents/")
        self.assertEqual(response.status_code, 200)
        results = response.data.get("results", response.data)
        self.assertEqual(len(results), 0)
