from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse

from apps.documents.models import SecureDocument
from apps.marketplace.models import Order
from apps.messaging.models import Conversation, Message

User = get_user_model()


class AdministrationPrivacyTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="panel-staff", password="Strong-Password-928!", is_staff=True
        )
        self.target = User.objects.create_user(
            username="panel-target", email="private-panel@example.test",
            phone_number="+989121234567", password="Strong-Password-928!"
        )
        user_type = ContentType.objects.get_for_model(User)
        self.staff.user_permissions.add(
            Permission.objects.get(content_type=user_type, codename="view_user"),
            Permission.objects.get(content_type=user_type, codename="change_user"),
        )
        self.client.force_login(self.staff)

    def test_staff_user_detail_hides_contact_and_privilege_fields(self):
        response = self.client.get(
            reverse("admin:accounts_user_change", args=[self.target.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.target.email)
        self.assertNotContains(response, self.target.phone_number)
        self.assertNotContains(response, "is_superuser")
        self.assertNotContains(response, "user_permissions")

    def test_staff_cannot_view_secure_documents_even_with_model_permission(self):
        content_type = ContentType.objects.get_for_model(SecureDocument)
        permission = Permission.objects.get(
            content_type=content_type, codename="view_securedocument"
        )
        self.staff.user_permissions.add(permission)
        response = self.client.get(reverse("admin:documents_securedocument_changelist"))
        self.assertIn(response.status_code, (302, 403))

    def test_private_messages_are_not_registered_in_admin(self):
        self.assertFalse(admin.site.is_registered(Conversation))
        self.assertFalse(admin.site.is_registered(Message))

    def test_staff_order_detail_does_not_render_shipping_personal_data(self):
        content_type = ContentType.objects.get_for_model(Order)
        self.staff.user_permissions.add(
            Permission.objects.get(content_type=content_type, codename="view_order")
        )
        order = Order.objects.create(
            buyer=self.target, total_amount=25000, currency="IRR",
            shipping_name="نام محرمانه گیرنده",
            shipping_phone="09121112233",
            shipping_address="نشانی کاملاً محرمانه آزمایشی",
        )
        response = self.client.get(
            reverse("admin:marketplace_order_change", args=[order.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "نام محرمانه گیرنده")
        self.assertNotContains(response, "09121112233")
        self.assertNotContains(response, "نشانی کاملاً محرمانه آزمایشی")
