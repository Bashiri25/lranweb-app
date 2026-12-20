import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("calendar", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="EventReminderDelivery",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("offset_minutes", models.PositiveIntegerField()),
                ("scheduled_for", models.DateTimeField()),
                ("delivered_at", models.DateTimeField(auto_now_add=True)),
                ("event", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reminder_deliveries", to="calendar.calendarevent")),
                ("participant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reminder_deliveries", to="calendar.eventparticipant")),
            ],
        ),
        migrations.AddConstraint(
            model_name="eventreminderdelivery",
            constraint=models.UniqueConstraint(fields=("event", "participant", "offset_minutes"), name="calendar_reminder_once_per_offset"),
        ),
        migrations.AddIndex(
            model_name="eventreminderdelivery",
            index=models.Index(fields=["event", "scheduled_for"], name="cal_reminder_sched_idx"),
        ),
        migrations.CreateModel(
            name="MeetingMinutes",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("draft", "پیش‌نویس"), ("published", "منتشرشده")], default="draft", max_length=12)),
                ("summary", models.TextField(blank=True, max_length=10000)),
                ("published_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_meeting_minutes", to=settings.AUTH_USER_MODEL)),
                ("event", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="minutes", to="calendar.calendarevent")),
                ("updated_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="updated_meeting_minutes", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="MeetingDecision",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200)),
                ("details", models.TextField(blank=True, max_length=3000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("minutes", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="decisions", to="calendar.meetingminutes")),
            ],
            options={"ordering": ["id"]},
        ),
        migrations.CreateModel(
            name="MeetingActionItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField(blank=True, max_length=3000)),
                ("due_at", models.DateTimeField(blank=True, null=True)),
                ("status", models.CharField(choices=[("open", "باز"), ("in_progress", "در حال انجام"), ("completed", "تکمیل‌شده"), ("cancelled", "لغوشده")], default="open", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("assignee", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="meeting_action_items", to=settings.AUTH_USER_MODEL)),
                ("minutes", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="action_items", to="calendar.meetingminutes")),
            ],
            options={"ordering": ["due_at", "id"]},
        ),
        migrations.AddIndex(
            model_name="meetingactionitem",
            index=models.Index(fields=["assignee", "status", "due_at"], name="cal_action_assignee_idx"),
        ),
    ]
