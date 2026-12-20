from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0014_manager_commission_payouts"),
    ]

    operations = [
        migrations.CreateModel(
            name="EmployeeSalaryExpense",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("employee_name", models.CharField(max_length=180)),
                ("employee_reference", models.CharField(blank=True, max_length=120)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=20)),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("salary_period_start", models.DateField()),
                ("salary_period_end", models.DateField()),
                ("payment_reference", models.CharField(blank=True, max_length=160)),
                ("note", models.TextField(blank=True, max_length=2000)),
                ("status", models.CharField(choices=[("pending", "در انتظار تأیید مدیر دیگر"), ("approved", "تأییدشده و کسرشده از درآمد"), ("rejected", "ردشده")], default="pending", max_length=10)),
                ("review_note", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("proposed_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="proposed_salary_expenses", to="commercial.platformmanageraccount")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reviewed_salary_expenses", to="commercial.platformmanageraccount")),
            ],
            options={"ordering": ["-salary_period_end", "-created_at"]},
        ),
        migrations.AddIndex(
            model_name="employeesalaryexpense",
            index=models.Index(fields=["currency", "status", "salary_period_end"], name="employee_salary_pool_idx"),
        ),
        migrations.AddConstraint(
            model_name="employeesalaryexpense",
            constraint=models.CheckConstraint(condition=models.Q(("amount__gt", 0)), name="employee_salary_amount_positive"),
        ),
        migrations.AddConstraint(
            model_name="employeesalaryexpense",
            constraint=models.CheckConstraint(condition=models.Q(("salary_period_end__gte", models.F("salary_period_start"))), name="employee_salary_period_valid"),
        ),
    ]
