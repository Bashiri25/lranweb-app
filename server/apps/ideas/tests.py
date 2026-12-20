from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from .serializers import IdeaSerializer


class IdeaTagValidationTests(SimpleTestCase):
    def setUp(self):
        self.serializer = IdeaSerializer()

    def test_trims_tags_and_removes_case_insensitive_duplicates(self):
        self.assertEqual(
            self.serializer.validate_tags(["  فناوری ", "فناوری", "هوش مصنوعی", "هوش مصنوعی "]),
            ["فناوری", "هوش مصنوعی"],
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
