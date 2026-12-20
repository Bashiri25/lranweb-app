from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("messaging", "0007_group_history_visibility"),
    ]

    operations = [
        migrations.AddField(
            model_name="participant",
            name="can_view_history",
            field=models.BooleanField(default=False),
        ),
    ]
