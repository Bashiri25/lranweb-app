from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0014_participant_mute_notifications"),
    ]

    operations = [
        migrations.AddField(
            model_name="participant",
            name="last_active_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="participant",
            name="typing_until",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
