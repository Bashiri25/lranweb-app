from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0012_task_dependencies"),
    ]

    operations = [
        migrations.AddField(
            model_name="teamtask",
            name="planned_start_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="teamtask",
            name="estimated_minutes",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
