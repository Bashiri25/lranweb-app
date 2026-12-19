from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from .models import SecureDocument, DocumentAccess
from .permissions import can_access_document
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

@override_settings(SECURE_DOCUMENT_ROOT=tempfile.gettempdir())
class GuestPublicDocumentAccessTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="public-doc-owner", password="StrongPass123!")
        self.public_document = SecureDocument.objects.create(
            owner=self.owner, title="سند عمومی", classification="public"
        )
        self.private_document = SecureDocument.objects.create(
            owner=self.owner, title="سند محرمانه", classification="confidential"
        )
        self.client = APIClient()

    def test_guest_list_contains_only_public_documents(self):
        response = self.client.get("/api/v1/documents/")
        self.assertEqual(response.status_code, 200)
        results = response.data.get("results", response.data)
        ids = {item["public_id"] for item in results}
        self.assertIn(str(self.public_document.public_id), ids)
        self.assertNotIn(str(self.private_document.public_id), ids)

    def test_guest_can_read_public_document_metadata(self):
        response = self.client.get("/api/v1/documents/" + str(self.public_document.public_id) + "/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "سند عمومی")

    def test_guest_cannot_read_private_document_even_with_its_identifier(self):
        response = self.client.get("/api/v1/documents/" + str(self.private_document.public_id) + "/")
        self.assertEqual(response.status_code, 404)

    def test_guest_can_download_public_document_but_not_private_document(self):
        self.public_document.file.save(
            "public-guest-test.txt",
            SimpleUploadedFile("public-guest-test.txt", b"public-content"),
            save=True,
        )
        self.private_document.file.save(
            "private-guest-test.txt",
            SimpleUploadedFile("private-guest-test.txt", b"private-content"),
            save=True,
        )
        public_response = self.client.get(
            "/api/v1/documents/" + str(self.public_document.public_id) + "/download/"
        )
        private_response = self.client.get(
            "/api/v1/documents/" + str(self.private_document.public_id) + "/download/"
        )
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(b"".join(public_response.streaming_content), b"public-content")
        self.assertEqual(private_response.status_code, 404)


class DocumentUploadValidationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="upload-owner", password="StrongPass123!")
        self.client = APIClient()
        self.client.force_authenticate(self.owner)

    def test_rejects_executable_file_extension(self):
        response = self.client.post("/api/v1/documents/", {
            "title": "Unsafe upload",
            "classification": "limited",
            "file": SimpleUploadedFile("payload.exe", b"not-an-executable"),
        }, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(SecureDocument.objects.filter(title="Unsafe upload").exists())

    def test_rejects_file_larger_than_limit(self):
        response = self.client.post("/api/v1/documents/", {
            "title": "Oversized upload",
            "classification": "limited",
            "file": SimpleUploadedFile("large.pdf", b"x" * (25 * 1024 * 1024 + 1)),
        }, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(SecureDocument.objects.filter(title="Oversized upload").exists())

    def test_accepts_allowed_document_extension(self):
        response = self.client.post("/api/v1/documents/", {
            "title": "Allowed upload",
            "classification": "limited",
            "file": SimpleUploadedFile("brief.pdf", b"%PDF-1.4 sample"),
        }, format="multipart")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(SecureDocument.objects.filter(title="Allowed upload").exists())

    def test_rejects_content_that_does_not_match_allowed_extension(self):
        response = self.client.post("/api/v1/documents/", {
            "title": "Fake PDF",
            "classification": "limited",
            "file": SimpleUploadedFile("fake.pdf", b"MZ executable payload"),
        }, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(SecureDocument.objects.filter(title="Fake PDF").exists())

    def test_rejects_invalid_office_archive(self):
        response = self.client.post("/api/v1/documents/", {
            "title": "Fake Word document",
            "classification": "limited",
            "file": SimpleUploadedFile("fake.docx", b"PK\\x03\\x04not-a-real-office-file"),
        }, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(SecureDocument.objects.filter(title="Fake Word document").exists())
