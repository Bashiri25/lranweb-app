import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0007_teambudgetchange"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="TeamTask",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("title", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True)),
                ("status", models.CharField(choices=[("todo", "برای انجام"), ("in_progress", "در حال انجام"), ("blocked", "متوقف‌شده"), ("done", "انجام‌شده"), ("cancelled", "لغوشده")], default="todo", max_length=16)),
                ("priority", models.CharField(choices=[("low", "کم"), ("normal", "معمولی"), ("high", "زیاد"), ("urgent", "فوری")], default="normal", max_length=10)),
                ("due_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("assignee", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="assigned_team_tasks", to=settings.AUTH_USER_MODEL)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_team_tasks", to=settings.AUTH_USER_MODEL)),
                ("parent", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="subtasks", to="teams.teamtask")),
                ("team", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="tasks", to="teams.team")),
            ],
            options={"ordering": ["-priority", "due_at", "-created_at"]},
        ),
        migrations.AddIndex(model_name="teamtask", index=models.Index(fields=["team", "status", "due_at"], name="team_task_board_idx")),
        migrations.AddIndex(model_name="teamtask", index=models.Index(fields=["assignee", "status"], name="team_task_assignee_idx")),
        migrations.AddConstraint(model_name="teamtask", constraint=models.CheckConstraint(condition=~models.Q(parent=models.F("id")), name="team_task_not_own_parent")),
    ]
