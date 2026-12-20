from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0017_equity_holder_commission_allocations"),
    ]

    operations = [
        migrations.CreateModel(
            name="EmployeeSalaryExpenseAllocation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("share_percent", models.DecimalField(decimal_places=2, max_digits=5)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=20)),
                ("currency", models.CharField(max_length=3)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("expense", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="owner_allocations", to="commercial.employeesalaryexpense")),
                ("holder", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="salary_expense_allocations", to="commercial.equityholder")),
                ("manager", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="salary_expense_allocations", to="commercial.platformmanageraccount")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="employeesalaryexpenseallocation",
            constraint=models.CheckConstraint(
                condition=(models.Q(("manager__isnull", False), ("holder__isnull", True))
                           | models.Q(("manager__isnull", True), ("holder__isnull", False))),
                name="salary_alloc_exactly_one_owner",
            ),
        ),
        migrations.AddConstraint(
            model_name="employeesalaryexpenseallocation",
            constraint=models.CheckConstraint(
                condition=models.Q(("share_percent__gt", 0), ("share_percent__lte", 100)),
                name="salary_alloc_share_range",
            ),
        ),
        migrations.AddConstraint(
            model_name="employeesalaryexpenseallocation",
            constraint=models.CheckConstraint(condition=models.Q(("amount__gte", 0)), name="salary_alloc_amount_nonnegative"),
        ),
        migrations.AddConstraint(
            model_name="employeesalaryexpenseallocation",
            constraint=models.UniqueConstraint(condition=models.Q(("manager__isnull", False)), fields=("expense", "manager"), name="salary_alloc_expense_manager_uniq"),
        ),
        migrations.AddConstraint(
            model_name="employeesalaryexpenseallocation",
            constraint=models.UniqueConstraint(condition=models.Q(("holder__isnull", False)), fields=("expense", "holder"), name="salary_alloc_expense_holder_uniq"),
        ),
    ]
