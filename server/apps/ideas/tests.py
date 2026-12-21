from django.test import SimpleTestCase

from .serializers import IdeaListQuerySerializer


class IdeaListQueryValidationTests(SimpleTestCase):
    def validate(self, **params):
        serializer = IdeaListQuerySerializer(data=params)
        return serializer

    def test_trims_search_and_industry_filters(self):
        serializer = self.validate(q="  robotics  ", industry="  Technology  ")
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data, {"q": "robotics", "industry": "Technology"})

    def test_rejects_search_longer_than_120_characters(self):
        serializer = self.validate(q="x" * 121)
        self.assertFalse(serializer.is_valid())
        self.assertIn("q", serializer.errors)

    def test_rejects_industry_longer_than_100_characters(self):
        serializer = self.validate(industry="x" * 101)
        self.assertFalse(serializer.is_valid())
        self.assertIn("industry", serializer.errors)

    def test_rejects_unknown_stage(self):
        serializer = self.validate(stage="not-a-stage")
        self.assertFalse(serializer.is_valid())
        self.assertIn("stage", serializer.errors)

    def test_accepts_supported_stage(self):
        serializer = self.validate(stage="prototype")
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["stage"], "prototype")

    def test_empty_filters_are_allowed(self):
        serializer = self.validate(q="   ", industry="")
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data, {"q": "", "industry": ""})
