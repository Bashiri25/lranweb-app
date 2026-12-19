from rest_framework.test import APITestCase


class GuestWorkspacePrivacyTests(APITestCase):
    def test_guest_cannot_list_or_create_workspaces(self):
        listing = self.client.get("/api/v1/workspace/")
        create = self.client.post("/api/v1/workspace/", {"title": "فضای مهمان"}, format="json")
        self.assertEqual(listing.status_code, 401)
        self.assertEqual(create.status_code, 401)

    def test_guest_cannot_access_tasks_or_milestones(self):
        tasks = self.client.get("/api/v1/workspace/tasks/")
        milestones = self.client.get("/api/v1/workspace/milestones/")
        self.assertEqual(tasks.status_code, 401)
        self.assertEqual(milestones.status_code, 401)
