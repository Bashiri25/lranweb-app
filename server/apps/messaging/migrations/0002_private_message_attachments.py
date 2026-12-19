# Generated manually to bring the messaging schema in line with its models.
import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models
import apps.messaging.storage


class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="conversation",
            name="conversation_type",
            field=models.CharField(
                choices=[
                    ("private", "خصوصی"), ("group", "گروهی"), ("idea", "ایده"),
                    ("investment", "سرمایه‌گذاری"), ("team", "تیم"), ("service", "خدمات"),
                ],
                default="private",
                max_length=16,
            ),
        ),
        migrations.AddField(
            model_name="conversation",
            name="context_public_id",
            field=models.UUIDField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name="CommunityGroup",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("description", models.TextField(blank=True, default="")),
                ("group_type", models.CharField(
                    choices=[
                        ("city", "شهری"), ("professional", "تخصصی"), ("career", "شغلی"),
                        ("entrepreneurship", "کارآفرینی"), ("education", "آموزشی"), ("topic", "موضوعی"),
                    ],
                    default="city", max_length=24,
                )),
                ("city", models.CharField(blank=True, default="", max_length=100)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("conversation", models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="community_group", to="messaging.conversation",
                )),
                ("created_by", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                    related_name="created_community_groups", to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "verbose_name": "گروه شهری",
                "verbose_name_plural": "گروه‌های شهری",
            },
        ),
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
                    choices=[("pending", "در انتظار بررسی امنیتی"), ("clean", "تأییدشده"), ("rejected", "ردشده")],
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
