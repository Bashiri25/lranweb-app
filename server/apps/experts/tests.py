from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import ExpertProfile

User = get_user_model()


class ExpertDirectoryQueryValidationTests(TestCase):
    def setUp(self):
        self.matching_user = User.objects.create_user(
            username="expert-match", password="StrongPass123!"
        )
        self.other_user = User.objects.create_user(
            username="expert-other", password="StrongPass123!"
        )
        self.matching_profile = ExpertProfile.objects.create(
            user=self.matching_user,
            headline="طراح وب",
            bio="طراحی و توسعه وب",
            city="کرج",
            skills=["طراحی وب"],
        )
        ExpertProfile.objects.create(
            user=self.other_user,
            headline="حسابدار",
            bio="خدمات مالی",
            city="تهران",
            skills=["حسابداری"],
        )
        self.client = APIClient()

    def test_search_trims_query_and_filters_by_city(self):
        response = self.client.get(
            "/api/v1/experts/profiles/?q=%20طراح%20&city=%20کرج%20"
        )
        self.assertEqual(response.status_code, 200)
        returned_ids = {
            item["public_id"] for item in response.data["results"]
        }
        self.assertEqual(returned_ids, {str(self.matching_profile.public_id)})

    def test_overlong_search_query_is_rejected(self):
        response = self.client.get(
            "/api/v1/experts/profiles/",
            {"q": "x" * 121},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("q", response.data)

    def test_overlong_city_is_rejected(self):
        response = self.client.get(
            "/api/v1/experts/profiles/",
            {"city": "x" * 101},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("city", response.data)

    def test_overlong_skill_is_rejected(self):
        response = self.client.get(
            "/api/v1/experts/profiles/",
            {"skill": "x" * 81},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("skill", response.data)

    def test_whitespace_only_filters_do_not_restrict_results(self):
        response = self.client.get(
            "/api/v1/experts/profiles/?q=%20%20&city=%20"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)

    def test_directory_remains_public(self):
        response = self.client.get("/api/v1/experts/profiles/")
        self.assertEqual(response.status_code, 200)
