from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

User = get_user_model()

class RegistrationTests(APITestCase):
    def test_user_can_register_and_password_is_hashed(self):
        response = self.client.post("/api/v1/accounts/register/", {
            "username": "new-idea-user",
            "password": "A-Long-Unique-Password-928!",
            "email": "new@example.com",
            "display_name": "کاربر آزمایشی",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username="new-idea-user")
        self.assertNotEqual(user.password, "A-Long-Unique-Password-928!")
        self.assertTrue(user.check_password("A-Long-Unique-Password-928!"))

    def test_weak_password_is_rejected(self):
        response = self.client.post("/api/v1/accounts/register/", {
            "username": "weak-user",
            "password": "12345678",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="weak-user").exists())
