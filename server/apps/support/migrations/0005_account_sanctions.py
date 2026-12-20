import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("support", "0004_moderation_appeals"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="AccountSanction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("kind", models.CharField(choices=[("temporary", "محدودیت موقت"), ("permanent", "مسدودسازی دائمی")], max_length=12)),
                ("status", models.CharField(choices=[("pending", "در انتظار تأیید مدیر دوم"), ("active", "اعمال‌شده"), ("rejected", "ردشده"), ("revoked", "لغوشده پس از اعتراض")], default="pending", max_length=12)),
                ("reason", models.TextField(max_length=3000)),
                ("starts_at", models.DateTimeField(blank=True, null=True)),
                ("expires_at", models.DateTimeField(blank=True, null=True)),
                ("approved_at", models.DateTimeField(blank=True, null=True)),
                ("revoked_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("approved_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="account_sanctions_approved", to=settings.AUTH_USER_MODEL)),
                ("requested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="account_sanctions_requested", to=settings.AUTH_USER_MODEL)),
                ("revoked_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="account_sanctions_revoked", to=settings.AUTH_USER_MODEL)),
                ("target_user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="account_sanctions", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(model_name="accountsanction", index=models.Index(fields=["target_user", "status"], name="account_sanction_user_idx")),
        migrations.AddIndex(model_name="accountsanction", index=models.Index(fields=["status", "created_at"], name="account_sanction_queue_idx")),
        migrations.CreateModel(
            name="AccountSanctionAppeal",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("body", models.TextField(max_length=3000)),
                ("status", models.CharField(choices=[("pending", "در انتظار رسیدگی"), ("upheld", "محدودیت تأیید شد"), ("overturned", "محدودیت لغو شد")], default="pending", max_length=12)),
                ("review_note", models.TextField(blank=True, default="", max_length=3000)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("appellant", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="account_sanction_appeals", to=settings.AUTH_USER_MODEL)),
                ("reviewer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="account_sanction_appeals_reviewed", to=settings.AUTH_USER_MODEL)),
                ("sanction", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="appeal", to="support.accountsanction")),
            ],
            options={"ordering": ["created_at", "pk"]},
        ),
        migrations.AddIndex(model_name="accountsanctionappeal", index=models.Index(fields=["status", "created_at"], name="sanction_appeal_queue_idx")),
        migrations.CreateModel(
            name="AccountSanctionAuditLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("action", models.CharField(max_length=32)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="account_sanction_audit_actions", to=settings.AUTH_USER_MODEL)),
                ("sanction", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="audit_logs", to="support.accountsanction")),
            ],
            options={"ordering": ["-created_at", "-pk"]},
        ),
        migrations.AddIndex(model_name="accountsanctionauditlog", index=models.Index(fields=["sanction", "-created_at"], name="sanction_audit_case_idx")),
    ]
