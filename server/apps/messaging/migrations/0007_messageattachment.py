# Generated for private message attachments.
import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models
import apps.messaging.storage


class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0006_communitygroup_created_by_communitygroup_description"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="MessageAttachment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("file", models.FileField(
                    storage=apps.messaging.storage.PrivateMessageAttachmentStorage(),
                    upload_to="message-attachments/%Y/%m/",
                )),
                ("original_name", models.CharField(max_length=255)),
                ("content_type", models.CharField(default="application/octet-stream", max_length=120)),
                ("size", models.PositiveBigIntegerField()),
                ("scan_status", models.CharField(
                    choices=[
                        ("pending", "در انتظار بررسی امنیتی"),
                        ("clean", "تأییدشده"),
                        ("rejected", "ردشده"),
                    ],
                    default="pending", max_length=12,
                )),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("deleted_at", models.DateTimeField(blank=True, null=True)),
                ("message", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="attachments", to="messaging.message",
                )),
                ("uploaded_by", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="message_attachments", to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={"ordering": ["created_at"]},
        ),
        migrations.AddIndex(
            model_name="messageattachment",
            index=models.Index(fields=["message", "scan_status", "deleted_at"], name="msg_attach_scan_idx"),
        ),
    ]
