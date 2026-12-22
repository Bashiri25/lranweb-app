import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
from django.db.models import F, Q


class Migration(migrations.Migration):
    dependencies = [
        ("calendar", "0002_reminders_and_minutes"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="EventResource",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("name", models.CharField(max_length=160)),
                ("resource_type", models.CharField(choices=[("room", "اتاق"), ("equipment", "تجهیزات"), ("other", "سایر")], default="room", max_length=16)),
                ("description", models.TextField(blank=True, max_length=2000)),
                ("location", models.CharField(blank=True, max_length=255)),
                ("capacity", models.PositiveIntegerField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_event_resources", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["resource_type", "name", "id"]},
        ),
        migrations.AddIndex(
            model_name="eventresource",
            index=models.Index(fields=["is_active", "resource_type"], name="cal_resource_active_type_idx"),
        ),
        migrations.CreateModel(
            name="ResourceReservation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("starts_at", models.DateTimeField()),
                ("ends_at", models.DateTimeField()),
                ("status", models.CharField(choices=[("reserved", "رزروشده"), ("cancelled", "لغوشده")], default="reserved", max_length=12)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("booked_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="calendar_resource_reservations", to=settings.AUTH_USER_MODEL)),
                ("event", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="resource_reservations", to="calendar.calendarevent")),
                ("resource", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="reservations", to="calendar.eventresource")),
            ],
            options={"ordering": ["starts_at", "id"]},
        ),
        migrations.AddConstraint(
            model_name="resourcereservation",
            constraint=models.UniqueConstraint(fields=("resource", "event"), name="cal_resource_event_unique"),
        ),
        migrations.AddConstraint(
            model_name="resourcereservation",
            constraint=models.CheckConstraint(condition=Q(ends_at__gt=F("starts_at")), name="cal_resource_reservation_end_after_start"),
        ),
        migrations.AddIndex(
            model_name="resourcereservation",
            index=models.Index(fields=["resource", "status", "starts_at", "ends_at"], name="cal_resource_booking_idx"),
        ),
        migrations.AddIndex(
            model_name="resourcereservation",
            index=models.Index(fields=["event", "status"], name="cal_event_resource_status_idx"),
        ),
    ]
