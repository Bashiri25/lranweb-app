import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0012_user_rating"),
    ]

    operations = [
        migrations.CreateModel(
            name="UserRatingReport",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("reason", models.CharField(max_length=1000)),
                ("status", models.CharField(choices=[("pending", "در انتظار بررسی"), ("upheld", "گزارش تأیید شد و نظر مخفی شد"), ("dismissed", "گزارش رد شد")], default="pending", max_length=16)),
                ("review_note", models.CharField(blank=True, default="", max_length=1000)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("rating", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="reports", to="accounts.userrating")),
                ("reporter", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="rating_reports_submitted", to=settings.AUTH_USER_MODEL)),
                ("reviewer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="rating_reports_reviewed", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["created_at", "pk"]},
        ),
        migrations.AddConstraint(
            model_name="userratingreport",
            constraint=models.UniqueConstraint(fields=("rating", "reporter"), name="unique_rating_reporter"),
        ),
        migrations.AddIndex(
            model_name="userratingreport",
            index=models.Index(fields=["status", "created_at"], name="rating_report_queue_idx"),
        ),
        migrations.CreateModel(
            name="UserRatingReportAppeal",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("body", models.CharField(max_length=2000)),
                ("status", models.CharField(choices=[("pending", "در انتظار رسیدگی"), ("confirmed", "مخفی‌سازی تأیید شد"), ("overturned", "مخفی‌سازی لغو شد")], default="pending", max_length=16)),
                ("review_note", models.CharField(blank=True, default="", max_length=1000)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("appellant", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="rating_report_appeals", to=settings.AUTH_USER_MODEL)),
                ("report", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="appeal", to="accounts.userratingreport")),
                ("reviewer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="rating_report_appeals_reviewed", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["created_at", "pk"]},
        ),
        migrations.AddIndex(
            model_name="userratingreportappeal",
            index=models.Index(fields=["status", "created_at"], name="rating_appeal_queue_idx"),
        ),
        migrations.CreateModel(
            name="UserRatingModerationAudit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("action", models.CharField(choices=[("reported", "گزارش ثبت شد"), ("report_reviewed", "گزارش بررسی شد"), ("appealed", "اعتراض ثبت شد"), ("appeal_reviewed", "اعتراض بررسی شد")], max_length=24)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="rating_moderation_actions", to=settings.AUTH_USER_MODEL)),
                ("report", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="audit_events", to="accounts.userratingreport")),
            ],
            options={"ordering": ["-created_at", "-pk"]},
        ),
        migrations.AddIndex(
            model_name="userratingmoderationaudit",
            index=models.Index(fields=["report", "-created_at"], name="rating_moderation_audit_idx"),
        ),
    ]
