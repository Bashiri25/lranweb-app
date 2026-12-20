import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("support", "0006_moderation_staff_access"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="AccountUserReport",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("category", models.CharField(choices=[("impersonation", "جعل هویت"), ("scam", "کلاهبرداری"), ("spam", "هرزنامه"), ("harassment", "آزار و تهدید"), ("fake_profile", "اطلاعات هویتی جعلی"), ("other", "سایر موارد")], max_length=20)),
                ("reason", models.TextField(max_length=3000)),
                ("status", models.CharField(choices=[("pending", "در انتظار بررسی"), ("confirmed", "گزارش تأیید شد"), ("dismissed", "گزارش رد شد"), ("duplicate", "گزارش تکراری")], default="pending", max_length=12)),
                ("review_note", models.CharField(blank=True, default="", max_length=1000)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("reporter", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="account_user_reports_submitted", to=settings.AUTH_USER_MODEL)),
                ("target_user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="account_user_reports_received", to=settings.AUTH_USER_MODEL)),
                ("reviewer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="account_user_reports_reviewed", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["created_at", "pk"]},
        ),
        migrations.AddConstraint(
            model_name="accountuserreport",
            constraint=models.UniqueConstraint(condition=models.Q(status="pending"), fields=("reporter", "target_user"), name="unique_pending_acct_report"),
        ),
        migrations.AddConstraint(
            model_name="accountuserreport",
            constraint=models.CheckConstraint(condition=~models.Q(reporter=models.F("target_user")), name="account_report_users_differ"),
        ),
        migrations.AddIndex(
            model_name="accountuserreport",
            index=models.Index(fields=["status", "created_at"], name="acct_user_report_queue_idx"),
        ),
        migrations.AddIndex(
            model_name="accountuserreport",
            index=models.Index(fields=["target_user", "status"], name="acct_user_report_target_idx"),
        ),
        migrations.CreateModel(
            name="AccountUserReportAuditLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("action", models.CharField(choices=[("submitted", "گزارش ثبت شد"), ("reviewed", "گزارش بررسی شد")], max_length=16)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="account_user_report_audit_actions", to=settings.AUTH_USER_MODEL)),
                ("report", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="audit_logs", to="support.accountuserreport")),
            ],
            options={"ordering": ["-created_at", "-pk"]},
        ),
        migrations.AddIndex(
            model_name="accountuserreportauditlog",
            index=models.Index(fields=["report", "-created_at"], name="acct_user_report_audit_idx"),
        ),
    ]
