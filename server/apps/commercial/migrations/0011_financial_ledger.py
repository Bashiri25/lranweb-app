import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0010_equity_transfer_status_label"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="FinancialAccount",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("code", models.SlugField(max_length=60)),
                ("title", models.CharField(max_length=140)),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("balance", models.DecimalField(decimal_places=2, default=0, max_digits=20)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["code", "currency"]},
        ),
        migrations.AddConstraint(
            model_name="financialaccount",
            constraint=models.UniqueConstraint(fields=("code", "currency"), name="commercial_fin_account_code_currency_uniq"),
        ),
        migrations.AddConstraint(
            model_name="financialaccount",
            constraint=models.CheckConstraint(condition=models.Q(("balance__gte", 0)), name="commercial_fin_account_balance_nonnegative"),
        ),
        migrations.CreateModel(
            name="FinancialTransaction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("direction", models.CharField(choices=[("in", "ورودی"), ("out", "خروجی")], max_length=3)),
                ("purpose", models.CharField(choices=[("capital", "آورده سرمایه"), ("investment", "سرمایه‌گذاری"), ("revenue", "درآمد"), ("expense", "هزینه"), ("refund", "بازپرداخت"), ("payout", "تسویه و پرداخت"), ("other", "سایر")], default="other", max_length=12)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=20)),
                ("description", models.CharField(max_length=500)),
                ("external_reference", models.CharField(blank=True, max_length=160)),
                ("status", models.CharField(choices=[("pending", "در انتظار تأیید مدیر دیگر"), ("approved", "ثبت‌شده در دفتر مالی"), ("rejected", "ردشده")], default="pending", max_length=10)),
                ("review_note", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("account", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transactions", to="commercial.financialaccount")),
                ("initiated_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="initiated_financial_transactions", to="commercial.platformmanageraccount")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reviewed_financial_transactions", to="commercial.platformmanageraccount")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="financialtransaction",
            constraint=models.CheckConstraint(condition=models.Q(("amount__gt", 0)), name="commercial_fin_tx_amount_positive"),
        ),
        migrations.AddIndex(
            model_name="financialtransaction",
            index=models.Index(fields=["status", "-created_at"], name="comm_fin_tx_status_idx"),
        ),
        migrations.CreateModel(
            name="FinancialLedgerEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("direction", models.CharField(choices=[("in", "ورودی"), ("out", "خروجی")], max_length=3)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=20)),
                ("balance_before", models.DecimalField(decimal_places=2, max_digits=20)),
                ("balance_after", models.DecimalField(decimal_places=2, max_digits=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("account", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="ledger_entries", to="commercial.financialaccount")),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="financial_ledger_entries", to=settings.AUTH_USER_MODEL)),
                ("transaction", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="ledger_entry", to="commercial.financialtransaction")),
            ],
            options={"ordering": ["-created_at", "-pk"]},
        ),
        migrations.AddConstraint(
            model_name="financialledgerentry",
            constraint=models.CheckConstraint(condition=models.Q(("amount__gt", 0)), name="commercial_fin_ledger_amount_positive"),
        ),
        migrations.AddConstraint(
            model_name="financialledgerentry",
            constraint=models.CheckConstraint(condition=models.Q(("balance_before__gte", 0), ("balance_after__gte", 0), _connector="AND"), name="commercial_fin_ledger_balances_nonnegative"),
        ),
        migrations.AddIndex(
            model_name="financialledgerentry",
            index=models.Index(fields=["account", "-created_at"], name="comm_fin_ledger_acc_idx"),
        ),
    ]
