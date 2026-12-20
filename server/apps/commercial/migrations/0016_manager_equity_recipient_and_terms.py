from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0015_employee_salary_expenses"),
    ]

    operations = [
        migrations.AddField(
            model_name="managerequitytransferrequest",
            name="recipient_manager",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name="incoming_equity_transfers", to="commercial.platformmanageraccount",
            ),
        ),
        migrations.AddField(
            model_name="managerequitytransferrequest",
            name="transfer_kind",
            field=models.CharField(
                choices=[("sale", "فروش"), ("gift", "هدیه"), ("assignment", "واگذاری")],
                default="assignment", max_length=12,
            ),
        ),
        migrations.AddField(
            model_name="managerequitytransferrequest",
            name="consideration_amount",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=20, null=True),
        ),
        migrations.AddField(
            model_name="managerequitytransferrequest",
            name="consideration_currency",
            field=models.CharField(default="IRR", max_length=3),
        ),
        migrations.AddConstraint(
            model_name="managerequitytransferrequest",
            constraint=models.CheckConstraint(
                condition=(models.Q(("recipient_holder__isnull", False), ("recipient_manager__isnull", True))
                           | models.Q(("recipient_holder__isnull", True), ("recipient_manager__isnull", False))
                           | models.Q(("recipient_holder__isnull", True), ("recipient_manager__isnull", True))),
                name="mgr_equity_exactly_one_recipient",
            ),
        ),
        migrations.AddConstraint(
            model_name="managerequitytransferrequest",
            constraint=models.CheckConstraint(
                condition=models.Q(("consideration_amount__isnull", True))
                          | models.Q(("consideration_amount__gte", 0)),
                name="mgr_equity_consideration_nonnegative",
            ),
        ),
    ]
