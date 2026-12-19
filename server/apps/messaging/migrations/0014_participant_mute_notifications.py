from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0013_message_attachments"),
    ]

    operations = [
        migrations.AddField(
            model_name="participant",
            name="is_muted",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="participant",
            name="muted_until",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
