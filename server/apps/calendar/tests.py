from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from .models import CalendarEvent, EventParticipant

User = get_user_model()


class CalendarEventAPITests(TestCase):
    def setUp(self):
        self.host = User.objects.create_user(username="host", password="Strong-test-pass-123")
        self.guest = User.objects.create_user(username="guest", password="Strong-test-pass-123")
        self.outsider = User.objects.create_user(username="outsider", password="Strong-test-pass-123")
        self.client = APIClient()
        self.start = timezone.now() + timedelta(days=2)
        self.end = self.start + timedelta(hours=1)

    def create_event(self, **kwargs):
        values = {
            "organizer": self.host,
            "title": "جلسه برنامه‌ریزی",
            "starts_at": self.start,
            "ends_at": self.end,
            "visibility": CalendarEvent.Visibility.INVITED,
        }
        values.update(kwargs)
        return CalendarEvent.objects.create(**values)

    def test_private_event_is_hidden_from_non_invited_user(self):
        event = self.create_event()
        self.client.force_authenticate(self.outsider)
        response = self.client.get(reverse("calendar-event-detail", kwargs={"public_id": event.public_id}))
        self.assertEqual(response.status_code, 404)

    def test_invited_user_can_view_private_event(self):
        event = self.create_event()
        EventParticipant.objects.create(event=event, user=self.guest, invited_by=self.host)
        self.client.force_authenticate(self.guest)
        response = self.client.get(reverse("calendar-event-detail", kwargs={"public_id": event.public_id}))
        self.assertEqual(response.status_code, 200)

    def test_public_event_is_visible_to_authenticated_user(self):
        event = self.create_event(visibility=CalendarEvent.Visibility.PUBLIC)
        self.client.force_authenticate(self.outsider)
        response = self.client.get(reverse("calendar-event-detail", kwargs={"public_id": event.public_id}))
        self.assertEqual(response.status_code, 200)

    def test_only_organizer_can_cancel_event(self):
        event = self.create_event()
        EventParticipant.objects.create(event=event, user=self.guest, invited_by=self.host)
        self.client.force_authenticate(self.guest)
        response = self.client.delete(reverse("calendar-event-detail", kwargs={"public_id": event.public_id}))
        self.assertEqual(response.status_code, 404)
        event.refresh_from_db()
        self.assertEqual(event.status, CalendarEvent.Status.SCHEDULED)

    def test_accepting_conflicting_invitation_is_rejected(self):
        event = self.create_event()
        EventParticipant.objects.create(event=event, user=self.guest, invited_by=self.host)
        conflicting = self.create_event(
            organizer=self.guest,
            title="برنامه دیگر",
            starts_at=self.start + timedelta(minutes=30),
            ends_at=self.end + timedelta(minutes=30),
        )
        self.client.force_authenticate(self.guest)
        response = self.client.post(
            reverse("calendar-event-respond", kwargs={"public_id": event.public_id}),
            {"response": "accepted"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        participant = EventParticipant.objects.get(event=event, user=self.guest)
        self.assertEqual(participant.response, EventParticipant.Response.PENDING)

    def test_organizer_conflict_blocks_event_creation(self):
        self.create_event()
        self.client.force_authenticate(self.host)
        response = self.client.post(
            reverse("calendar-event-list"),
            {
                "title": "جلسه متداخل",
                "starts_at": (self.start + timedelta(minutes=15)).isoformat(),
                "ends_at": (self.end + timedelta(minutes=15)).isoformat(),
                "visibility": "private",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_event_requires_end_after_start(self):
        self.client.force_authenticate(self.host)
        response = self.client.post(
            reverse("calendar-event-list"),
            {
                "title": "زمان نامعتبر",
                "starts_at": self.start.isoformat(),
                "ends_at": self.start.isoformat(),
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
