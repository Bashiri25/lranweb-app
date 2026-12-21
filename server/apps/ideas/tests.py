from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from .serializers import IdeaListQuerySerializer, IdeaSerializer


class IdeaTagValidationTests(SimpleTestCase):
    def setUp(self):
        self.serializer = IdeaSerializer()

    def test_trims_tags_and_removes_case_insensitive_duplicates(self):
        self.assertEqual(
            self.serializer.validate_tags(["  Technology ", "technology", "هوش مصنوعی "]),
            ["Technology", "هوش مصنوعی"],
        )

    def test_accepts_an_empty_tag_list(self):
        self.assertEqual(self.serializer.validate_tags([]), [])

    def test_rejects_non_list_values(self):
        with self.assertRaises(ValidationError):
            self.serializer.validate_tags("فناوری")

    def test_rejects_more_than_twenty_tags(self):
        with self.assertRaises(ValidationError):
            self.serializer.validate_tags([f"tag-{index}" for index in range(21)])

    def test_rejects_non_string_tags(self):
        with self.assertRaises(ValidationError):
            self.serializer.validate_tags(["فناوری", 123])

    def test_rejects_blank_tags(self):
        with self.assertRaises(ValidationError):
            self.serializer.validate_tags(["فناوری", "   "])

    def test_rejects_tags_longer_than_forty_characters(self):
        with self.assertRaises(ValidationError):
            self.serializer.validate_tags(["الف" * 41])


class IdeaListQueryValidationTests(SimpleTestCase):
    def test_trims_search_and_industry_filters(self):
        serializer = IdeaListQuerySerializer(data={
            "q": "  robotics  ",
            "industry": "  Technology  ",
        })
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data, {
            "q": "robotics",
            "industry": "Technology",
        })

    def test_rejects_search_terms_longer_than_120_characters(self):
        serializer = IdeaListQuerySerializer(data={"q": "x" * 121})
        self.assertFalse(serializer.is_valid())
        self.assertIn("q", serializer.errors)

    def test_rejects_industry_filters_longer_than_100_characters(self):
        serializer = IdeaListQuerySerializer(data={"industry": "x" * 101})
        self.assertFalse(serializer.is_valid())
        self.assertIn("industry", serializer.errors)

    def test_rejects_unknown_project_stages(self):
        serializer = IdeaListQuerySerializer(data={"stage": "not-a-stage"})
        self.assertFalse(serializer.is_valid())
        self.assertIn("stage", serializer.errors)

    def test_accepts_known_project_stages(self):
        serializer = IdeaListQuerySerializer(data={"stage": "prototype"})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["stage"], "prototype")
