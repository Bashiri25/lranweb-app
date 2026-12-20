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
