from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0008_messagereport"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="message",
            index=models.Index(
                fields=["sender", "created_at"],
                name="msg_sender_created_idx",
            ),
        ),
    ]
