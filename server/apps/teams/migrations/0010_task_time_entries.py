import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0009_taskdiscussion"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="TeamTaskTimeEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("duration_minutes", models.PositiveIntegerField()),
                ("note", models.CharField(blank=True, max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("task", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="time_entries", to="teams.teamtask")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="team_task_time_entries", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="teamtasktimeentry",
            index=models.Index(fields=["task", "created_at"], name="task_time_entry_idx"),
        ),
        migrations.AddConstraint(
            model_name="teamtasktimeentry",
            constraint=models.CheckConstraint(condition=models.Q(("duration_minutes__gt", 0)), name="task_time_duration_positive"),
        ),
    ]
