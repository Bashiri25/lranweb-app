import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("support", "0005_account_sanctions"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ModerationStaffAuditLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("action", models.CharField(max_length=24)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="moderation_staff_audit_actions", to=settings.AUTH_USER_MODEL)),
                ("staff_user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="moderation_staff_audit_events", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at", "-pk"]},
        ),
        migrations.AddIndex(
            model_name="moderationstaffauditlog",
            index=models.Index(fields=["staff_user", "-created_at"], name="mod_staff_audit_user_idx"),
        ),

        migrations.CreateModel(
            name="ModerationStaffAccess",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("is_active", models.BooleanField(default=True)),
                ("can_request_sanctions", models.BooleanField(default=True)),
                ("max_duration_minutes", models.PositiveIntegerField(default=1440)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("assigned_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="moderation_staff_assignments", to=settings.AUTH_USER_MODEL)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="moderation_staff_access", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="moderationstaffaccess",
            constraint=models.CheckConstraint(
                condition=models.Q(max_duration_minutes__gte=1) & models.Q(max_duration_minutes__lte=43200),
                name="moderation_staff_duration_limit",
            ),
        ),
    ]
