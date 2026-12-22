import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("marketplace", "0027_align_marketplace_index_names"),
    ]

    operations = [
        migrations.CreateModel(
            name="PlatformEmployeeRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("category", models.CharField(choices=[("work", "امور کاری"), ("leave", "مرخصی"), ("payment", "حقوق و پرداخت"), ("equipment", "تجهیزات"), ("access", "دسترسی"), ("other", "سایر")], max_length=16)),
                ("subject", models.CharField(max_length=180)),
                ("body", models.TextField(max_length=5000)),
                ("priority", models.CharField(choices=[("normal", "معمولی"), ("high", "زیاد"), ("urgent", "فوری")], default="normal", max_length=8)),
                ("status", models.CharField(choices=[("pending", "در انتظار بررسی"), ("approved", "تأییدشده"), ("rejected", "ردشده")], default="pending", max_length=10)),
                ("resolution", models.CharField(blank=True, max_length=1500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("decided_at", models.DateTimeField(blank=True, null=True)),
                ("decided_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="decided_employee_requests", to=settings.AUTH_USER_MODEL)),
                ("submitted_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_employee_requests", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["status", "-created_at"], name="platform_emp_req_status_idx"),
                    models.Index(fields=["submitted_by", "-created_at"], name="platform_emp_req_user_idx"),
                ],
            },
        ),
        migrations.AddConstraint(
            model_name="platformemployeerequest",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(status="pending", decided_by__isnull=True, decided_at__isnull=True)
                    | models.Q(status__in=["approved", "rejected"], decided_by__isnull=False, decided_at__isnull=False)
                ),
                name="emp_req_decision_state_chk",
            ),
        ),
        migrations.CreateModel(
            name="PlatformEmployeeRequestDecision",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("decision", models.CharField(choices=[("approved", "تأیید"), ("rejected", "رد")], max_length=10)),
                ("resolution", models.CharField(blank=True, max_length=1500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_employee_request_decisions", to=settings.AUTH_USER_MODEL)),
                ("request", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="decisions", to="marketplace.platformemployeerequest")),
            ],
            options={
                "ordering": ["-created_at"],
                "constraints": [
                    models.UniqueConstraint(fields=("request",), name="uniq_platform_emp_req_decision"),
                ],
            },
        ),
    ]
