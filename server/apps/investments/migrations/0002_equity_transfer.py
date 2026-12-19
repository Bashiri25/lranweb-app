# Generated manually for the equity transfer approval workflow.
import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ("investments", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="EquityTransfer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("shares", models.PositiveBigIntegerField()),
                ("note", models.CharField(blank=True, max_length=300)),
                ("recipient_approved", models.BooleanField(default=False)),
                ("owner_approved", models.BooleanField(default=False)),
                ("status", models.CharField(choices=[("pending", "در انتظار تأیید"), ("completed", "تکمیل‌شده"), ("rejected", "ردشده"), ("cancelled", "لغوشده")], default="pending", max_length=12)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("from_holder", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="equity_transfers_sent", to=settings.AUTH_USER_MODEL)),
                ("to_holder", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="equity_transfers_received", to=settings.AUTH_USER_MODEL)),
                ("idea", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="equity_transfers", to="ideas.idea")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="equitytransfer",
            constraint=models.CheckConstraint(condition=~models.Q(from_holder=models.F("to_holder")), name="equity_transfer_distinct_holders"),
        ),
        migrations.AddConstraint(
            model_name="equitytransfer",
            constraint=models.CheckConstraint(condition=models.Q(shares__gt=0), name="equity_transfer_positive_shares"),
        ),
    ]
