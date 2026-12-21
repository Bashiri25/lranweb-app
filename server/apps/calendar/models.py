import uuid

from django.conf import settings
from django.db import models
from django.db.models import F, Q


class CalendarEvent(models.Model):
    class EventType(models.TextChoices):
        MEETING = "meeting", "جلسه"
        WEBINAR = "webinar", "وبینار"
        CONFERENCE = "conference", "همایش"
        WORKSHOP = "workshop", "کارگاه"
        OTHER = "other", "سایر"

    class Visibility(models.TextChoices):
        PRIVATE = "private", "خصوصی"
        INVITED = "invited", "فقط دعوت‌شدگان"
        PUBLIC = "public", "عمومی"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "برنامه‌ریزی‌شده"
        CANCELLED = "cancelled", "لغوشده"
        COMPLETED = "completed", "پایان‌یافته"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="organized_calendar_events",
    )
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True, max_length=5000)
    event_type = models.CharField(max_length=16, choices=EventType.choices, default=EventType.MEETING)
    visibility = models.CharField(max_length=12, choices=Visibility.choices, default=Visibility.INVITED)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SCHEDULED)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    timezone_name = models.CharField(max_length=64, default="Asia/Tehran")
    location = models.CharField(max_length=255, blank=True)
    meeting_url = models.URLField(max_length=500, blank=True)
    capacity = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["starts_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(ends_at__gt=F("starts_at")),
                name="calendar_event_end_after_start",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "starts_at"], name="cal_event_status_start_idx"),
            models.Index(fields=["organizer", "starts_at"], name="cal_event_host_start_idx"),
            models.Index(fields=["visibility", "status", "starts_at"], name="cal_event_public_idx"),
        ]

    def __str__(self):
        return self.title


class EventParticipant(models.Model):
    class Role(models.TextChoices):
        HOST = "host", "میزبان"
        PARTICIPANT = "participant", "شرکت‌کننده"

    class Response(models.TextChoices):
        PENDING = "pending", "در انتظار پاسخ"
        ACCEPTED = "accepted", "پذیرفته‌شده"
        DECLINED = "declined", "ردشده"

    event = models.ForeignKey(CalendarEvent, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="calendar_invitations")
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.PARTICIPANT)
    response = models.CharField(max_length=10, choices=Response.choices, default=Response.PENDING)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="sent_calendar_invitations",
    )
    invited_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["invited_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["event", "user"], name="calendar_event_user_unique"),
        ]
        indexes = [
            models.Index(fields=["user", "response"], name="cal_part_user_resp_idx"),
        ]

    def __str__(self):
        return f"{self.user_id}:{self.event_id}:{self.response}"



class EventReminderDelivery(models.Model):
    """Idempotency record for one reminder delivery to one attendee."""
    event = models.ForeignKey(CalendarEvent, on_delete=models.CASCADE, related_name="reminder_deliveries")
    participant = models.ForeignKey(EventParticipant, on_delete=models.CASCADE, related_name="reminder_deliveries")
    offset_minutes = models.PositiveIntegerField()
    scheduled_for = models.DateTimeField()
    delivered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "participant", "offset_minutes"],
                name="calendar_reminder_once_per_offset",
            ),
        ]
        indexes = [models.Index(fields=["event", "scheduled_for"], name="cal_reminder_sched_idx")]


class MeetingMinutes(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PUBLISHED = "published", "منتشرشده"

    event = models.OneToOneField(CalendarEvent, on_delete=models.CASCADE, related_name="minutes")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    summary = models.TextField(blank=True, max_length=10000)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_meeting_minutes"
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="updated_meeting_minutes"
    )
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class MeetingDecision(models.Model):
    minutes = models.ForeignKey(MeetingMinutes, on_delete=models.CASCADE, related_name="decisions")
    title = models.CharField(max_length=200)
    details = models.TextField(blank=True, max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]


class MeetingActionItem(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "باز"
        IN_PROGRESS = "in_progress", "در حال انجام"
        COMPLETED = "completed", "تکمیل‌شده"
        CANCELLED = "cancelled", "لغوشده"

    minutes = models.ForeignKey(MeetingMinutes, on_delete=models.CASCADE, related_name="action_items")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, max_length=3000)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="meeting_action_items"
    )
    due_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["due_at", "id"]
        indexes = [models.Index(fields=["assignee", "status", "due_at"], name="cal_action_assignee_idx")]



class EventResource(models.Model):
    class ResourceType(models.TextChoices):
        ROOM = "room", "اتاق"
        EQUIPMENT = "equipment", "تجهیزات"
        OTHER = "other", "سایر"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=160)
    resource_type = models.CharField(max_length=16, choices=ResourceType.choices, default=ResourceType.ROOM)
    description = models.TextField(blank=True, max_length=2000)
    location = models.CharField(max_length=255, blank=True)
    capacity = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_event_resources",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["resource_type", "name", "id"]
        indexes = [
            models.Index(fields=["is_active", "resource_type"], name="cal_resource_active_type_idx"),
        ]

    def __str__(self):
        return self.name


class ResourceReservation(models.Model):
    class Status(models.TextChoices):
        RESERVED = "reserved", "رزروشده"
        CANCELLED = "cancelled", "لغوشده"
        RELEASED = "released", "آزادشده پس از پایان رویداد"

    resource = models.ForeignKey(EventResource, on_delete=models.PROTECT, related_name="reservations")
    event = models.ForeignKey(CalendarEvent, on_delete=models.CASCADE, related_name="resource_reservations")
    booked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="calendar_resource_reservations",
    )
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.RESERVED)
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["starts_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["resource", "event"], name="cal_resource_event_unique"),
            models.CheckConstraint(
                condition=Q(ends_at__gt=F("starts_at")),
                name="cal_resource_reservation_end_after_start",
            ),
        ]
        indexes = [
            models.Index(fields=["resource", "status", "starts_at", "ends_at"], name="cal_resource_booking_idx"),
            models.Index(fields=["event", "status"], name="cal_event_resource_status_idx"),
        ]
