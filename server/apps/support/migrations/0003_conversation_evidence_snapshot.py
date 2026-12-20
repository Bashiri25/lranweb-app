from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("support", "0002_moderation_reports_and_audit"),
    ]

    operations = [
        migrations.AddField(
            model_name="supportticket",
            name="reported_conversation_snapshot",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
