from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0007_manager_governance"),
    ]

    operations = [
        migrations.CreateModel(
            name="ManagerEquityTransferRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("recipient_name", models.CharField(max_length=180)),
                ("recipient_identifier", models.CharField(blank=True, max_length=180)),
                ("equity_percent", models.DecimalField(decimal_places=2, max_digits=5)),
                ("reason", models.TextField(blank=True, max_length=5000)),
                ("status", models.CharField(choices=[
                    ("pending", "در انتظار تأیید مدیر دیگر"),
                    ("approved", "تأییدشده برای اقدام رسمی"),
                    ("rejected", "ردشده"),
                    ("cancelled", "لغوشده"),
                ], default="pending", max_length=12)),
                ("review_note", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("from_manager", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="equity_transfer_requests", to="commercial.platformmanageraccount")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reviewed_equity_transfers", to="commercial.platformmanageraccount")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="managerequitytransferrequest",
            constraint=models.CheckConstraint(condition=models.Q(("equity_percent__gt", 0), ("equity_percent__lte", 100), _connector="AND"), name="mgr_equity_percent_range"),
        ),
        migrations.AddIndex(
            model_name="managerequitytransferrequest",
            index=models.Index(fields=["status", "-created_at"], name="mgr_equity_status_idx"),
        ),
    ]
