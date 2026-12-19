# Generated for the messaging edit-history feature.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0016_message_pin"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="MessageEdit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("previous_body", models.TextField(max_length=5000)),
                ("edited_at", models.DateTimeField(auto_now_add=True)),
                ("editor", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="message_edits",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("message", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="edit_history",
                    to="messaging.message",
                )),
            ],
            options={
                "ordering": ["-edited_at", "-pk"],
            },
        ),
        migrations.AddIndex(
            model_name="messageedit",
            index=models.Index(fields=["message", "edited_at"], name="msg_edit_history_idx"),
        ),
    ]
