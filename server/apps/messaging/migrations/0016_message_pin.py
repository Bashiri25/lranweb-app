from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0015_participant_presence"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="MessagePin",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("pinned_at", models.DateTimeField(auto_now_add=True)),
                ("message", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="pin_record", to="messaging.message")),
                ("pinned_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pinned_messages", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-pinned_at"]},
        ),
        migrations.AddConstraint(
            model_name="messagepin",
            constraint=models.UniqueConstraint(fields=("message",), name="unique_message_pin"),
        ),
    ]
