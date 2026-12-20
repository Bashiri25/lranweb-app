import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Extension",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("slug", models.SlugField(max_length=80, unique=True)),
                ("name", models.CharField(max_length=120)),
                ("version", models.CharField(max_length=32)),
                ("description", models.CharField(blank=True, max_length=500)),
                ("publisher", models.CharField(blank=True, max_length=120)),
                ("manifest", models.JSONField(blank=True, default=dict)),
                ("settings_schema", models.JSONField(blank=True, default=dict)),
                ("settings", models.JSONField(blank=True, default=dict)),
                ("status", models.CharField(choices=[("draft", "پیش‌نویس"), ("review", "در حال بررسی"), ("approved", "تأییدشده"), ("enabled", "فعال"), ("disabled", "غیرفعال"), ("rejected", "ردشده")], default="draft", max_length=12)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reviewed_extensions", to=settings.AUTH_USER_MODEL)),
                ("submitted_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="submitted_extensions", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["name", "slug"]},
        ),
        migrations.AddIndex(
            model_name="extension",
            index=models.Index(fields=["status", "updated_at"], name="extension_status_updated_idx"),
        ),
    ]
