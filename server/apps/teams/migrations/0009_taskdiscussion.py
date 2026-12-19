import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0008_teamtask"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="TeamTaskComment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("body", models.TextField(max_length=4000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("author", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="team_task_comments", to=settings.AUTH_USER_MODEL)),
                ("task", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="comments", to="teams.teamtask")),
            ],
            options={"ordering": ["created_at"]},
        ),
        migrations.AddIndex(model_name="teamtaskcomment", index=models.Index(fields=["task", "created_at"], name="task_comment_timeline_idx")),
        migrations.CreateModel(
            name="TeamTaskActivity",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_type", models.CharField(choices=[("created", "ایجاد وظیفه"), ("status_changed", "تغییر وضعیت"), ("commented", "ثبت دیدگاه"), ("assignee_changed", "تغییر مسئول"), ("due_date_changed", "تغییر مهلت")], max_length=24)),
                ("details", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="team_task_activity", to=settings.AUTH_USER_MODEL)),
                ("task", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="activity", to="teams.teamtask")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(model_name="teamtaskactivity", index=models.Index(fields=["task", "-created_at"], name="task_activity_timeline_idx")),
    ]
