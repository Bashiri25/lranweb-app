import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("support", "0003_conversation_evidence_snapshot"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="moderationauditlog",
            name="action",
            field=models.CharField(
                choices=[
                    ("evidence_viewed", "مشاهده مستندات پرونده"),
                    ("decision_recorded", "ثبت رأی داوری"),
                    ("ticket_updated", "تغییر وضعیت پرونده"),
                    ("appeal_submitted", "ثبت اعتراض به رأی"),
                    ("appeal_reviewed", "رسیدگی به اعتراض"),
                ],
                max_length=24,
            ),
        ),
        migrations.CreateModel(
            name="ModerationAppeal",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("body", models.TextField(max_length=3000)),
                ("status", models.CharField(
                    choices=[
                        ("pending", "در انتظار رسیدگی"),
                        ("confirmed", "رأی قبلی تأیید شد"),
                        ("overturned", "رأی قبلی نقض شد"),
                    ],
                    default="pending", max_length=16,
                )),
                ("review_note", models.TextField(blank=True, default="", max_length=3000)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("appellant", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="moderation_appeals", to=settings.AUTH_USER_MODEL,
                )),
                ("reviewer", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="moderation_appeals_reviewed", to=settings.AUTH_USER_MODEL,
                )),
                ("ticket", models.OneToOneField(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="appeal", to="support.supportticket",
                )),
            ],
            options={"ordering": ["created_at", "pk"]},
        ),
        migrations.AddIndex(
            model_name="moderationappeal",
            index=models.Index(fields=["status", "created_at"], name="moderation_appeal_queue_idx"),
        ),
    ]
