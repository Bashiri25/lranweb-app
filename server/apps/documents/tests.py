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


@override_settings(PRIVATE_DOCUMENT_MAX_UPLOAD_BYTES=5, MEDIA_ROOT=tempfile.gettempdir())
class PrivateDocumentUploadLimitTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="upload-limit-owner", password="StrongPass123!")
        self.client = APIClient()
        self.client.force_authenticate(self.owner)

    def test_rejects_file_larger_than_configured_limit(self):
        response = self.client.post(
            "/api/v1/documents/",
            {"title": "Too large", "file": SimpleUploadedFile("large.txt", b"123456")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(SecureDocument.objects.filter(owner=self.owner, title="Too large").exists())

    def test_accepts_file_at_configured_limit(self):
        response = self.client.post(
            "/api/v1/documents/",
            {"title": "Within limit", "file": SimpleUploadedFile("small.txt", b"12345")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(SecureDocument.objects.filter(owner=self.owner, title="Within limit").exists())


class SecureDocumentUploadValidationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="upload-owner",
            password="StrongPass123!",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.url = "/api/v1/documents/"

    def test_rejects_executable_extension(self):
        upload = SimpleUploadedFile(
            "payload.exe",
            b"MZ" + b"\x00" * 30,
            content_type="application/octet-stream",
        )
        response = self.client.post(
            self.url,
            {"title": "Bad file", "file": upload},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(SecureDocument.objects.filter(title="Bad file").exists())

    def test_rejects_mime_and_extension_spoofing(self):
        upload = SimpleUploadedFile(
            "picture.png",
            b"this is not a png image",
            content_type="image/png",
        )
        response = self.client.post(
            self.url,
            {"title": "Spoofed image", "file": upload},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(SecureDocument.objects.filter(title="Spoofed image").exists())

    def test_rejects_svg_active_content(self):
        upload = SimpleUploadedFile(
            "image.svg",
            b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            content_type="image/svg+xml",
        )
        response = self.client.post(
            self.url,
            {"title": "SVG upload", "file": upload},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_file_over_size_limit(self):
        upload = SimpleUploadedFile(
            "large.txt",
            b"a" * (20 * 1024 * 1024 + 1),
            content_type="text/plain",
        )
        response = self.client.post(
            self.url,
            {"title": "Oversized", "file": upload},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_accepts_utf8_persian_text(self):
        from .serializers import SecureDocumentSerializer

        upload = SimpleUploadedFile(
            "notes.txt",
            "یادداشت خصوصی ایده‌آفرین".encode("utf-8"),
            content_type="text/plain",
        )
        serializer = SecureDocumentSerializer(data={
            "title": "یادداشت",
            "file": upload,
        })
        self.assertTrue(serializer.is_valid(), serializer.errors)
