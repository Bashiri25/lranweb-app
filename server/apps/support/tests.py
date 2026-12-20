from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from apps.commercial.models import PlatformManagerAccount
from .models import SupportTicket, SupportTicketMessage

User = get_user_model()


class SupportTicketAccessTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="ticket_owner", password="test-pass-123")
        self.other = User.objects.create_user(username="ticket_other", password="test-pass-123")
        self.manager_user = User.objects.create_user(username="ticket_manager", password="test-pass-123")
        self.manager = PlatformManagerAccount.objects.create(user=self.manager_user, slot=PlatformManagerAccount.Slot.FIRST)
        self.ticket = SupportTicket.objects.create(user=self.owner, kind=SupportTicket.Kind.REPORT, subject="گزارش مشکل", description="شرح گزارش")

    def test_user_cannot_read_another_users_ticket(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(reverse("support-ticket-detail", kwargs={"public_id": self.ticket.public_id}))
        self.assertEqual(response.status_code, 404)

    def test_manager_can_reply_and_user_sees_public_reply(self):
        self.client.force_authenticate(self.manager_user)
        response = self.client.post(reverse("support-ticket-reply", kwargs={"public_id": self.ticket.public_id}), {"body": "گزارش شما بررسی شد."}, format="json")
        self.assertEqual(response.status_code, 201)
        self.client.force_authenticate(self.owner)
        detail = self.client.get(reverse("support-ticket-detail", kwargs={"public_id": self.ticket.public_id}))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.data["messages"]), 1)

    def test_internal_note_is_hidden_from_ticket_owner(self):
        self.client.force_authenticate(self.manager_user)
        response = self.client.post(reverse("support-ticket-reply", kwargs={"public_id": self.ticket.public_id}), {"body": "یادداشت داخلی", "is_internal": True}, format="json")
        self.assertEqual(response.status_code, 201)
        self.client.force_authenticate(self.owner)
        detail = self.client.get(reverse("support-ticket-detail", kwargs={"public_id": self.ticket.public_id}))
        self.assertEqual(detail.data["messages"], [])

    def test_regular_user_cannot_create_internal_note(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(reverse("support-ticket-reply", kwargs={"public_id": self.ticket.public_id}), {"body": "یادداشت", "is_internal": True}, format="json")
        self.assertEqual(response.status_code, 403)
