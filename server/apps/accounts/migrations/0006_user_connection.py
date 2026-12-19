import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0005_user_professional_profile"),
    ]

    operations = [
        migrations.CreateModel(
            name="UserConnection",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("status", models.CharField(choices=[("pending", "در انتظار"), ("accepted", "پذیرفته‌شده"), ("rejected", "ردشده")], default="pending", max_length=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("responded_at", models.DateTimeField(blank=True, null=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("recipient", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="received_connection_requests", to=settings.AUTH_USER_MODEL)),
                ("requester", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="sent_connection_requests", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.AddConstraint(
            model_name="userconnection",
            constraint=models.UniqueConstraint(fields=("requester", "recipient"), name="unique_user_connection_pair"),
        ),
        migrations.AddConstraint(
            model_name="userconnection",
            constraint=models.CheckConstraint(condition=~models.Q(requester=models.F("recipient")), name="connection_users_must_differ"),
        ),
    ]
