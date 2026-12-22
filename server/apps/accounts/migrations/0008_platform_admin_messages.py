from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0007_platform_employee_request_audit_events"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PlatformAdminMessage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("body", models.TextField(max_length=5000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("read_at", models.DateTimeField(blank=True, null=True)),
                ("recipient", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="platform_admin_messages_received",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("sender", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="platform_admin_messages_sent",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "ordering": ["created_at"],
                "indexes": [
                    models.Index(fields=["sender", "recipient", "created_at"], name="acc_padmin_msg_sender_idx"),
                    models.Index(fields=["recipient", "read_at"], name="acc_padmin_msg_recipient_idx"),
                ],
            },
        ),
        migrations.AddConstraint(
            model_name="platformadminmessage",
            constraint=models.CheckConstraint(
                condition=~models.Q(sender=models.F("recipient")),
                name="acc_padmin_msg_no_self",
            ),
        ),
    ]
