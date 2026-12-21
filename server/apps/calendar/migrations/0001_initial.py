# Generated manually for the calendar application.
import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
from django.db.models import F, Q


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="CalendarEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("title", models.CharField(max_length=160)),
                ("description", models.TextField(blank=True, max_length=5000)),
                ("event_type", models.CharField(choices=[("meeting", "جلسه"), ("webinar", "وبینار"), ("conference", "همایش"), ("workshop", "کارگاه"), ("other", "سایر")], default="meeting", max_length=16)),
                ("visibility", models.CharField(choices=[("private", "خصوصی"), ("invited", "فقط دعوت‌شدگان"), ("public", "عمومی")], default="invited", max_length=12)),
                ("status", models.CharField(choices=[("scheduled", "برنامه‌ریزی‌شده"), ("cancelled", "لغوشده"), ("completed", "پایان‌یافته")], default="scheduled", max_length=12)),
                ("starts_at", models.DateTimeField()),
                ("ends_at", models.DateTimeField()),
                ("timezone_name", models.CharField(default="Asia/Tehran", max_length=64)),
                ("location", models.CharField(blank=True, max_length=255)),
                ("meeting_url", models.URLField(blank=True, max_length=500)),
                ("capacity", models.PositiveIntegerField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("organizer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="organized_calendar_events", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["starts_at", "id"]},
        ),
        migrations.CreateModel(
            name="EventParticipant",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("role", models.CharField(choices=[("host", "میزبان"), ("participant", "شرکت‌کننده")], default="participant", max_length=12)),
                ("response", models.CharField(choices=[("pending", "در انتظار پاسخ"), ("accepted", "پذیرفته‌شده"), ("declined", "ردشده")], default="pending", max_length=10)),
                ("invited_at", models.DateTimeField(auto_now_add=True)),
                ("responded_at", models.DateTimeField(blank=True, null=True)),
                ("event", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="participants", to="calendar.calendarevent")),
                ("invited_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sent_calendar_invitations", to=settings.AUTH_USER_MODEL)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="calendar_invitations", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["invited_at", "id"]},
        ),
        migrations.AddConstraint(
            model_name="calendarevent",
            constraint=models.CheckConstraint(condition=Q(ends_at__gt=F("starts_at")), name="calendar_event_end_after_start"),
        ),
        migrations.AddIndex(
            model_name="calendarevent",
            index=models.Index(fields=["status", "starts_at"], name="cal_event_status_start_idx"),
        ),
        migrations.AddIndex(
            model_name="calendarevent",
            index=models.Index(fields=["organizer", "starts_at"], name="cal_event_host_start_idx"),
        ),
        migrations.AddIndex(
            model_name="calendarevent",
            index=models.Index(fields=["visibility", "status", "starts_at"], name="cal_event_public_idx"),
        ),
        migrations.AddConstraint(
            model_name="eventparticipant",
            constraint=models.UniqueConstraint(fields=("event", "user"), name="calendar_event_user_unique"),
        ),
        migrations.AddIndex(
            model_name="eventparticipant",
            index=models.Index(fields=["user", "response"], name="cal_part_user_resp_idx"),
        ),
    ]
