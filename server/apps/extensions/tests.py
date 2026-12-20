from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Extension


class ExtensionRegistryTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_superuser(username="extension-admin", password="StrongPass123!")
        self.member = User.objects.create_user(username="extension-member", password="StrongPass123!")
        self.client = APIClient()
        self.url = "/api/v1/extensions/"

    def test_enabled_extensions_are_listed_without_private_settings(self):
        extension = Extension.objects.create(
            slug="calendar-widget", name="Calendar", version="1.0.0",
            manifest={"api_version": "v1", "capabilities": ["add_dashboard_widget"]},
            settings={"secret": "never expose"},
            status=Extension.Status.ENABLED,
        )
        self.client.force_authenticate(self.member)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(str(response.data[0]["public_id"]), str(extension.public_id))
        self.assertNotIn("settings", response.data[0])
        self.assertNotIn("secret", str(response.data))

    def test_non_admin_cannot_register_extension(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(self.url + "manage/", {
            "slug": "bad-extension", "name": "Bad", "version": "1.0.0",
            "manifest": {"capabilities": ["execute_arbitrary_code"]},
        }, format="json")
        self.assertEqual(response.status_code, 403)

    def test_superuser_can_register_but_cannot_directly_enable(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(self.url + "manage/", {
            "slug": "calendar-widget", "name": "Calendar", "version": "1.0.0",
            "manifest": {"api_version": "v1", "capabilities": ["add_dashboard_widget"]},
            "status": "enabled",
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_remote_entrypoints_are_rejected_until_a_sandboxed_loader_exists(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(self.url + "manage/", {
            "slug": "remote-addon", "name": "Remote", "version": "1.0.0",
            "manifest": {"api_version": "v1", "capabilities": [], "entrypoints": {"script": "https://evil.example/plugin.js"}},
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Extension.objects.filter(slug="remote-addon").exists())

    def test_invalid_capability_is_rejected(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(self.url + "manage/", {
            "slug": "bad-extension", "name": "Bad", "version": "1.0.0",
            "manifest": {"capabilities": ["execute_arbitrary_code"]},
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_review_lifecycle_is_enforced(self):
        extension = Extension.objects.create(slug="test-addon", name="Test", version="1.0")
        self.client.force_authenticate(self.admin)
        response = self.client.post(f"{self.url}{extension.public_id}/review/", {"decision": "enable"})
        self.assertEqual(response.status_code, 400)
        self.client.post(f"{self.url}{extension.public_id}/review/", {"decision": "submit"})
        self.client.post(f"{self.url}{extension.public_id}/review/", {"decision": "approve"})
        enabled = self.client.post(f"{self.url}{extension.public_id}/review/", {"decision": "enable"})
        self.assertEqual(enabled.status_code, 200)
        self.assertEqual(enabled.data["status"], Extension.Status.ENABLED)
