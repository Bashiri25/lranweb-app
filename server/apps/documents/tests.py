from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from unittest.mock import patch
from .models import SecureDocument, DocumentAccess
from .permissions import can_access_document
from .serializers import SecureDocumentSerializer
from .antivirus import MalwareDetected, AntivirusUnavailable
import tempfile

User = get_user_model()

@override_settings(MEDIA_ROOT=tempfile.gettempdir())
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

@override_settings(MEDIA_ROOT=tempfile.gettempdir())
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
    def test_owner_can_download_uploaded_file(self):
        self.document.file.save("private.txt", SimpleUploadedFile("private.txt", b"secret-content"), save=True)
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"/api/v1/documents/{self.document.public_id}/download/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"secret-content")
    def test_non_owner_without_grant_cannot_download(self):
        self.document.file.save("private.txt", SimpleUploadedFile("private.txt", b"secret-content"), save=True)
        self.client.force_authenticate(self.reader)
        response = self.client.get(f"/api/v1/documents/{self.document.public_id}/download/")
        self.assertEqual(response.status_code, 404)

class PrivateDocumentStorageTests(TestCase):
    def test_document_storage_has_no_public_url_and_is_outside_media_root(self):
        from django.conf import settings
        from pathlib import Path
        storage = SecureDocument._meta.get_field("file").storage
        private_root = Path(storage.location).resolve()
        media_root = Path(settings.MEDIA_ROOT).resolve()
        self.assertIsNone(storage.base_url)
        self.assertEqual(storage.file_permissions_mode, 0o600)
        self.assertEqual(storage.directory_permissions_mode, 0o700)
        with self.assertRaises(ValueError):
            storage.url("private.txt")
        self.assertNotEqual(private_root, media_root)
        self.assertFalse(private_root.is_relative_to(media_root))


class DocumentAccessListPrivacyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="access-owner", password="StrongPass123!")
        self.reader = User.objects.create_user(username="access-reader", password="StrongPass123!")
        self.document = SecureDocument.objects.create(
            owner=self.owner, title="Shared document", classification="limited"
        )
        self.grant = DocumentAccess.objects.create(
            document=self.document, user=self.reader, granted_by=self.owner
        )
        self.client = APIClient()
        self.url = f"/api/v1/documents/{self.document.public_id}/access/"

    def test_only_document_owner_can_list_access_grants(self):
        self.client.force_authenticate(self.reader)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        results = response.data.get("results", response.data)
        self.assertEqual(len(results), 0)

    def test_owner_can_list_access_grants(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        results = response.data.get("results", response.data)
        self.assertEqual(len(results), 1)


class DocumentGrantExpiryValidationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="expiry-owner", password="StrongPass123!")
        self.reader = User.objects.create_user(username="expiry-reader", password="StrongPass123!")
        self.document = SecureDocument.objects.create(
            owner=self.owner, title="Expiry document", classification="limited"
        )
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.url = f"/api/v1/documents/{self.document.public_id}/grant/"

    def test_rejects_expiry_without_timezone(self):
        response = self.client.post(self.url, {
            "user_id": str(self.reader.public_id),
            "expires_at": "2030-01-01T10:00:00"
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_accepts_future_timezone_aware_expiry(self):
        response = self.client.post(self.url, {
            "user_id": str(self.reader.public_id),
            "expires_at": "2030-01-01T10:00:00+03:30"
        }, format="json")
        self.assertEqual(response.status_code, 201)

@override_settings(MAX_UPLOAD_BYTES=100, ANTIVIRUS_SCAN_ENABLED=True)
class DocumentMalwareScanTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="malware-upload-owner", password="StrongPass123!")

    def test_upload_is_scanned_before_serializer_accepts_it(self):
        uploaded = SimpleUploadedFile("notes.txt", b"safe document")
        with patch("apps.documents.serializers.scan_uploaded_file") as scanner:
            serializer = SecureDocumentSerializer(data={
                "title": "Notes",
                "classification": "limited",
                "file": uploaded,
            })
            self.assertTrue(serializer.is_valid(), serializer.errors)
            scanner.assert_called_once_with(uploaded)

    def test_infected_upload_is_rejected(self):
        uploaded = SimpleUploadedFile("infected.txt", b"malware sample")
        with patch(
            "apps.documents.serializers.scan_uploaded_file",
            side_effect=MalwareDetected(),
        ):
            serializer = SecureDocumentSerializer(data={
                "title": "Unsafe file",
                "classification": "limited",
                "file": uploaded,
            })
            self.assertFalse(serializer.is_valid())
            self.assertIn("file", serializer.errors)

    def test_upload_fails_closed_when_scanner_is_unavailable(self):
        uploaded = SimpleUploadedFile("unknown.txt", b"cannot scan")
        with patch(
            "apps.documents.serializers.scan_uploaded_file",
            side_effect=AntivirusUnavailable(),
        ):
            serializer = SecureDocumentSerializer(data={
                "title": "Unscanned file",
                "classification": "limited",
                "file": uploaded,
            })
            self.assertFalse(serializer.is_valid())
            self.assertIn("file", serializer.errors)

    def test_oversized_upload_is_rejected_before_scanning(self):
        uploaded = SimpleUploadedFile("large.txt", b"x" * 101)
        with patch("apps.documents.serializers.scan_uploaded_file") as scanner:
            serializer = SecureDocumentSerializer(data={
                "title": "Large file",
                "classification": "limited",
                "file": uploaded,
            })
            self.assertFalse(serializer.is_valid())
            self.assertIn("file", serializer.errors)
            scanner.assert_not_called()

