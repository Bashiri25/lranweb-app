import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0012_unique_financial_reference"),
    ]

    operations = [
        migrations.CreateModel(
            name="ManagerEquityOpeningProposal",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("manager_one_percent", models.DecimalField(decimal_places=2, max_digits=5)),
                ("manager_two_percent", models.DecimalField(decimal_places=2, max_digits=5)),
                ("reason", models.TextField(blank=True, max_length=3000)),
                ("status", models.CharField(choices=[("pending", "در انتظار تأیید مدیر دیگر"), ("approved", "تأیید و ثبت‌شده"), ("rejected", "ردشده")], default="pending", max_length=10)),
                ("review_note", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("proposed_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="equity_opening_proposals", to="commercial.platformmanageraccount")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reviewed_equity_openings", to="commercial.platformmanageraccount")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="managerequityopeningproposal",
            constraint=models.CheckConstraint(
                condition=models.Q(("manager_one_percent__gte", 0), ("manager_one_percent__lte", 100), ("manager_two_percent__gte", 0), ("manager_two_percent__lte", 100)),
                name="equity_opening_each_share_range",
            ),
        ),
        migrations.AddConstraint(
            model_name="managerequityopeningproposal",
            constraint=models.CheckConstraint(
                condition=models.Q(("manager_one_percent", 100 - models.F("manager_two_percent"))),
                name="equity_opening_total_exactly_100",
            ),
        ),
        migrations.AddConstraint(
            model_name="managerequityopeningproposal",
            constraint=models.UniqueConstraint(condition=models.Q(("status", "pending")), fields=("status",), name="one_pending_equity_opening_proposal"),
        ),
        migrations.AddConstraint(
            model_name="managerequityopeningproposal",
            constraint=models.UniqueConstraint(condition=models.Q(("status", "approved")), fields=("status",), name="one_approved_equity_opening_proposal"),
        ),
        migrations.AlterField(
            model_name="equityledgerentry",
            name="holder",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="ledger_entries", to="commercial.equityholder"),
        ),
        migrations.AddField(
            model_name="equityledgerentry",
            name="manager",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="direct_equity_ledger_entries", to="commercial.platformmanageraccount"),
        ),
        migrations.AddConstraint(
            model_name="equityledgerentry",
            constraint=models.CheckConstraint(
                condition=(models.Q(("holder__isnull", False), ("manager__isnull", True)) | models.Q(("holder__isnull", True), ("manager__isnull", False))),
                name="equity_ledger_exactly_one_owner",
            ),
        ),
    ]
