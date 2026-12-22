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



class MeetingMinutesAPITests(CalendarEventAPITests):
    def test_draft_minutes_are_hidden_from_attendees_until_published(self):
        from .models import MeetingMinutes

        event = self.create_event()
        EventParticipant.objects.create(
            event=event,
            user=self.guest,
            invited_by=self.host,
            response=EventParticipant.Response.ACCEPTED,
            responded_at=timezone.now(),
        )
        self.client.force_authenticate(self.host)
        draft = self.client.put(
            reverse("calendar-event-minutes", kwargs={"public_id": event.public_id}),
            {"summary": "جمع‌بندی محرمانه"},
            format="json",
        )
        self.assertEqual(draft.status_code, 200)
        self.client.force_authenticate(self.guest)
        hidden = self.client.get(reverse("calendar-event-minutes", kwargs={"public_id": event.public_id}))
        self.assertEqual(hidden.status_code, 404)
        self.client.force_authenticate(self.host)
        published = self.client.post(reverse("calendar-event-minutes", kwargs={"public_id": event.public_id}))
        self.assertEqual(published.status_code, 200)
        self.client.force_authenticate(self.guest)
        visible = self.client.get(reverse("calendar-event-minutes", kwargs={"public_id": event.public_id}))
        self.assertEqual(visible.status_code, 200)
        self.assertEqual(visible.data["summary"], "جمع‌بندی محرمانه")
        self.assertEqual(
            MeetingMinutes.objects.get(event=event).status,
            MeetingMinutes.Status.PUBLISHED,
        )

    def test_non_attendee_cannot_read_published_minutes(self):
        event = self.create_event()
        from .models import MeetingMinutes
        MeetingMinutes.objects.create(
            event=event,
            summary="متن جلسه",
            status=MeetingMinutes.Status.PUBLISHED,
            created_by=self.host,
            updated_by=self.host,
            published_at=timezone.now(),
        )
        self.client.force_authenticate(self.outsider)
        response = self.client.get(reverse("calendar-event-minutes", kwargs={"public_id": event.public_id}))
        self.assertEqual(response.status_code, 404)

    def test_action_item_assignee_must_be_an_accepted_attendee(self):
        event = self.create_event()
        EventParticipant.objects.create(
            event=event,
            user=self.guest,
            invited_by=self.host,
            response=EventParticipant.Response.PENDING,
        )
        self.client.force_authenticate(self.host)
        response = self.client.put(
            reverse("calendar-event-minutes", kwargs={"public_id": event.public_id}),
            {
                "summary": "جمع‌بندی",
                "action_items": [{
                    "title": "پیگیری",
                    "assignee_public_id": str(self.guest.public_id),
                }],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_published_minutes_cannot_be_overwritten(self):
        from .models import MeetingMinutes
        event = self.create_event()
        MeetingMinutes.objects.create(
            event=event,
            status=MeetingMinutes.Status.PUBLISHED,
            summary="نسخه نهایی",
            created_by=self.host,
            updated_by=self.host,
            published_at=timezone.now(),
        )
        self.client.force_authenticate(self.host)
        response = self.client.put(
            reverse("calendar-event-minutes", kwargs={"public_id": event.public_id}),
            {"summary": "تغییر غیرمجاز"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(MeetingMinutes.objects.get(event=event).summary, "نسخه نهایی")


class EventReminderCommandTests(CalendarEventAPITests):
    def test_due_reminder_creates_one_notification_and_is_idempotent(self):
        from django.core.management import call_command
        from apps.notifications.models import Notification
        from .models import EventReminderDelivery

        event = self.create_event(
            starts_at=timezone.now() + timedelta(minutes=60),
            ends_at=timezone.now() + timedelta(minutes=120),
        )
        EventParticipant.objects.update_or_create(
            event=event,
            user=self.host,
            defaults={
                "invited_by": self.host,
                "role": EventParticipant.Role.HOST,
                "response": EventParticipant.Response.ACCEPTED,
                "responded_at": timezone.now(),
            },
        )
        self.client.force_authenticate(self.host)
        call_command("dispatch_event_reminders", once=True)
        call_command("dispatch_event_reminders", once=True)
        self.assertEqual(
            EventReminderDelivery.objects.filter(event=event, participant__user=self.host, offset_minutes=60).count(),
            1,
        )
        self.assertEqual(
            Notification.objects.filter(recipient=self.host, target_id=str(event.public_id)).count(),
            1,
        )

    def test_old_reminder_is_not_sent_for_event_already_near(self):
        from django.core.management import call_command
        from apps.notifications.models import Notification
        from .models import EventReminderDelivery

        event = self.create_event(
            starts_at=timezone.now() + timedelta(minutes=10),
            ends_at=timezone.now() + timedelta(minutes=70),
        )
        EventParticipant.objects.create(
            event=event,
            user=self.host,
            invited_by=self.host,
            role=EventParticipant.Role.HOST,
            response=EventParticipant.Response.ACCEPTED,
            responded_at=timezone.now(),
        )
        call_command("dispatch_event_reminders", once=True)
        self.assertEqual(EventReminderDelivery.objects.filter(event=event).count(), 0)
        self.assertEqual(Notification.objects.filter(target_id=str(event.public_id)).count(), 0)



class CalendarScheduleSafetyTests(CalendarEventAPITests):
    def test_event_time_cannot_change_after_attendee_accepts(self):
        event = self.create_event()
        EventParticipant.objects.create(
            event=event,
            user=self.guest,
            invited_by=self.host,
            response=EventParticipant.Response.ACCEPTED,
            responded_at=timezone.now(),
        )
        self.client.force_authenticate(self.host)
        response = self.client.patch(
            reverse("calendar-event-detail", kwargs={"public_id": event.public_id}),
            {"starts_at": (self.start + timedelta(hours=2)).isoformat(),
             "ends_at": (self.end + timedelta(hours=2)).isoformat()},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        event.refresh_from_db()
        self.assertEqual(event.starts_at, self.start)



class CalendarNotificationTests(CalendarEventAPITests):
    def test_inviting_user_creates_private_event_notification(self):
        from apps.notifications.models import Notification

        event = self.create_event()
        self.client.force_authenticate(self.host)
        response = self.client.post(
            reverse("calendar-event-invite", kwargs={"public_id": event.public_id}),
            {"user_public_id": str(self.guest.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        notification = Notification.objects.get(recipient=self.guest)
        self.assertEqual(notification.target_type, "calendar_event")
        self.assertEqual(notification.target_id, str(event.public_id))
        self.assertEqual(notification.actor, self.host)

    def test_invitation_response_notifies_organizer(self):
        from apps.notifications.models import Notification

        event = self.create_event()
        EventParticipant.objects.create(event=event, user=self.guest, invited_by=self.host)
        self.client.force_authenticate(self.guest)
        response = self.client.post(
            reverse("calendar-event-respond", kwargs={"public_id": event.public_id}),
            {"response": "declined"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        notification = Notification.objects.get(recipient=self.host)
        self.assertEqual(notification.title, "پاسخ دعوت رویداد")



class EventResourceReservationTests(CalendarEventAPITests):
    def create_resource(self, **kwargs):
        from .models import EventResource
        values = {
            "name": "اتاق جلسات A",
            "resource_type": EventResource.ResourceType.ROOM,
            "location": "طبقه دوم",
            "capacity": 12,
            "created_by": self.host,
        }
        values.update(kwargs)
        return EventResource.objects.create(**values)

    def test_only_staff_can_create_resources(self):
        self.client.force_authenticate(self.host)
        response = self.client.post(
            reverse("calendar-resource-list"),
            {"name": "اتاق غیرمجاز", "resource_type": "room"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.host.is_staff = True
        self.host.save(update_fields=["is_staff"])
        response = self.client.post(
            reverse("calendar-resource-list"),
            {"name": "اتاق مدیریت", "resource_type": "room"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)

    def test_event_organizer_can_reserve_resource(self):
        event = self.create_event(capacity=8)
        resource = self.create_resource()
        self.client.force_authenticate(self.host)
        response = self.client.post(
            reverse("calendar-event-resources", kwargs={"public_id": event.public_id}),
            {"resource_public_id": str(resource.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["resource_public_id"], str(resource.public_id))

    def test_overlapping_event_cannot_reserve_same_resource(self):
        from .models import ResourceReservation
        event_one = self.create_event()
        event_two = self.create_event(
            organizer=self.guest,
            title="جلسه دوم",
            starts_at=self.start + timedelta(minutes=30),
            ends_at=self.end + timedelta(minutes=30),
        )
        resource = self.create_resource()
        ResourceReservation.objects.create(
            resource=resource,
            event=event_one,
            booked_by=self.host,
            starts_at=event_one.starts_at,
            ends_at=event_one.ends_at,
        )
        self.client.force_authenticate(self.guest)
        response = self.client.post(
            reverse("calendar-event-resources", kwargs={"public_id": event_two.public_id}),
            {"resource_public_id": str(resource.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_non_organizer_cannot_reserve_or_cancel_resource(self):
        event = self.create_event()
        resource = self.create_resource()
        EventParticipant.objects.create(
            event=event,
            user=self.guest,
            invited_by=self.host,
            response=EventParticipant.Response.ACCEPTED,
            responded_at=timezone.now(),
        )
        self.client.force_authenticate(self.guest)
        response = self.client.post(
            reverse("calendar-event-resources", kwargs={"public_id": event.public_id}),
            {"resource_public_id": str(resource.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_cancelling_reservation_makes_resource_available_again(self):
        from .models import ResourceReservation
        event = self.create_event()
        resource = self.create_resource()
        ResourceReservation.objects.create(
            resource=resource,
            event=event,
            booked_by=self.host,
            starts_at=event.starts_at,
            ends_at=event.ends_at,
        )
        self.client.force_authenticate(self.host)
        response = self.client.delete(
            reverse(
                "calendar-event-resource-detail",
                kwargs={"public_id": event.public_id, "resource_public_id": resource.public_id},
            )
        )
        self.assertEqual(response.status_code, 204)
        reservation = ResourceReservation.objects.get(resource=resource, event=event)
        self.assertEqual(reservation.status, ResourceReservation.Status.CANCELLED)
        available = self.client.get(
            reverse("calendar-resource-list"),
            {"starts_at": self.start.isoformat(), "ends_at": self.end.isoformat()},
        )
        self.assertEqual(available.status_code, 200)
        available_ids = {item["public_id"] for item in available.data["results"]}
        self.assertIn(str(resource.public_id), available_ids)

    def test_event_reschedule_rejects_resource_conflict(self):
        from .models import EventResource, ResourceReservation
        event_one = self.create_event()
        resource = self.create_resource()
        ResourceReservation.objects.create(
            resource=resource,
            event=event_one,
            booked_by=self.host,
            starts_at=event_one.starts_at,
            ends_at=event_one.ends_at,
        )
        event_two = self.create_event(
            organizer=self.guest,
            title="جلسه دوم",
            starts_at=self.start + timedelta(days=1),
            ends_at=self.end + timedelta(days=1),
        )
        ResourceReservation.objects.create(
            resource=resource,
            event=event_two,
            booked_by=self.guest,
            starts_at=event_two.starts_at,
            ends_at=event_two.ends_at,
        )
        self.client.force_authenticate(self.host)
        response = self.client.patch(
            reverse("calendar-event-detail", kwargs={"public_id": event_one.public_id}),
            {
                "starts_at": event_two.starts_at.isoformat(),
                "ends_at": event_two.ends_at.isoformat(),
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)



class EventResourceCancellationTests(CalendarEventAPITests):
    def test_cancelling_event_releases_its_resource_reservations(self):
        from .models import EventResource, ResourceReservation

        event = self.create_event()
        resource = EventResource.objects.create(
            name="اتاق جلسه",
            resource_type=EventResource.ResourceType.ROOM,
            created_by=self.host,
        )
        ResourceReservation.objects.create(
            resource=resource,
            event=event,
            booked_by=self.host,
            starts_at=event.starts_at,
            ends_at=event.ends_at,
        )
        self.client.force_authenticate(self.host)
        response = self.client.delete(
            reverse("calendar-event-detail", kwargs={"public_id": event.public_id})
        )
        self.assertEqual(response.status_code, 204)
        reservation = ResourceReservation.objects.get(resource=resource, event=event)
        self.assertEqual(reservation.status, ResourceReservation.Status.CANCELLED)



class CompletePastEventsCommandTests(CalendarEventAPITests):
    def test_command_completes_past_events_and_releases_resources(self):
        from django.core.management import call_command
        from .models import EventResource, ResourceReservation

        past_start = timezone.now() - timedelta(hours=3)
        past_end = timezone.now() - timedelta(hours=2)
        event = self.create_event(starts_at=past_start, ends_at=past_end)
        resource = EventResource.objects.create(
            name="اتاق جلسه پایان‌یافته",
            resource_type=EventResource.ResourceType.ROOM,
            created_by=self.host,
        )
        reservation = ResourceReservation.objects.create(
            resource=resource,
            event=event,
            booked_by=self.host,
            starts_at=past_start,
            ends_at=past_end,
        )

        call_command("complete_past_events", "--once")

        event.refresh_from_db()
        reservation.refresh_from_db()
        self.assertEqual(event.status, CalendarEvent.Status.COMPLETED)
        self.assertEqual(reservation.status, ResourceReservation.Status.RELEASED)
        self.assertIsNone(reservation.cancelled_at)

    def test_command_does_not_complete_future_or_cancelled_events(self):
        from django.core.management import call_command

        future_event = self.create_event()
        cancelled_event = self.create_event(
            title="رویداد لغوشده",
            starts_at=timezone.now() - timedelta(hours=3),
            ends_at=timezone.now() - timedelta(hours=2),
            status=CalendarEvent.Status.CANCELLED,
        )

        call_command("complete_past_events", "--once")

        future_event.refresh_from_db()
        cancelled_event.refresh_from_db()
        self.assertEqual(future_event.status, CalendarEvent.Status.SCHEDULED)
        self.assertEqual(cancelled_event.status, CalendarEvent.Status.CANCELLED)

    def test_command_is_idempotent(self):
        from django.core.management import call_command

        event = self.create_event(
            starts_at=timezone.now() - timedelta(hours=2),
            ends_at=timezone.now() - timedelta(hours=1),
        )
        call_command("complete_past_events", "--once")
        call_command("complete_past_events", "--once")
        event.refresh_from_db()
        self.assertEqual(event.status, CalendarEvent.Status.COMPLETED)



class MeetingActionItemStatusTests(CalendarEventAPITests):
    def create_published_action_item(self, status="open"):
        from .models import MeetingMinutes, MeetingActionItem

        event = self.create_event()
        EventParticipant.objects.create(
            event=event,
            user=self.guest,
            invited_by=self.host,
            response=EventParticipant.Response.ACCEPTED,
            responded_at=timezone.now(),
        )
        minutes = MeetingMinutes.objects.create(
            event=event,
            status=MeetingMinutes.Status.PUBLISHED,
            summary="صورت‌جلسه منتشرشده",
            created_by=self.host,
            updated_by=self.host,
            published_at=timezone.now(),
        )
        item = MeetingActionItem.objects.create(
            minutes=minutes,
            title="آماده‌سازی گزارش",
            assignee=self.guest,
            status=status,
        )
        return event, item

    def test_assignee_can_move_open_action_to_in_progress_and_completed(self):
        event, item = self.create_published_action_item()
        self.client.force_authenticate(self.guest)
        url = reverse(
            "calendar-action-item-status",
            kwargs={"public_id": event.public_id, "item_id": item.id},
        )
        response = self.client.patch(url, {"status": "in_progress"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "in_progress")
        response = self.client.patch(url, {"status": "completed"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "completed")

    def test_assignee_cannot_cancel_or_reopen_action(self):
        event, item = self.create_published_action_item()
        self.client.force_authenticate(self.guest)
        url = reverse(
            "calendar-action-item-status",
            kwargs={"public_id": event.public_id, "item_id": item.id},
        )
        response = self.client.patch(url, {"status": "cancelled"}, format="json")
        self.assertEqual(response.status_code, 400)
        item.status = "completed"
        item.save(update_fields=["status"])
        response = self.client.patch(url, {"status": "open"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_organizer_can_cancel_action_item(self):
        event, item = self.create_published_action_item()
        self.client.force_authenticate(self.host)
        response = self.client.patch(
            reverse(
                "calendar-action-item-status",
                kwargs={"public_id": event.public_id, "item_id": item.id},
            ),
            {"status": "cancelled"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "cancelled")

    def test_unrelated_user_cannot_view_or_change_action_status(self):
        event, item = self.create_published_action_item()
        self.client.force_authenticate(self.outsider)
        response = self.client.patch(
            reverse(
                "calendar-action-item-status",
                kwargs={"public_id": event.public_id, "item_id": item.id},
            ),
            {"status": "completed"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
