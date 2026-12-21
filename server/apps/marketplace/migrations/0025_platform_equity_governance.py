import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("marketplace", "0024_one_pending_payment_per_order"),
    ]

    operations = [
        migrations.CreateModel(
            name="PlatformEquityConfiguration",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("singleton_key", models.CharField(default="platform", editable=False, max_length=16, unique=True)),
                ("total_shares", models.PositiveBigIntegerField(default=10000)),
                ("initialized_at", models.DateTimeField(auto_now_add=True)),
                ("initialized_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_configurations", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="PlatformEquityHolding",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("shares", models.PositiveBigIntegerField(default=0)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_holding", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddConstraint(
            model_name="platformequityholding",
            constraint=models.CheckConstraint(condition=models.Q(shares__gte=0), name="platform_equity_shares_nonnegative"),
        ),
        migrations.CreateModel(
            name="PlatformEquityTransferRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("shares", models.PositiveBigIntegerField()),
                ("status", models.CharField(choices=[("pending", "در انتظار تأیید"), ("approved", "تأیید و اجراشده"), ("rejected", "ردشده")], default="pending", max_length=12)),
                ("note", models.CharField(blank=True, max_length=500)),
                ("decision_note", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("decided_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_transfer_decisions", to=settings.AUTH_USER_MODEL)),
                ("from_holder", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_transfers_out", to=settings.AUTH_USER_MODEL)),
                ("requested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_transfer_requests", to=settings.AUTH_USER_MODEL)),
                ("to_holder", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_transfers_in", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [models.Index(fields=["status", "-created_at"], name="platform_equity_transfer_status_idx")],
            },
        ),
        migrations.AddConstraint(
            model_name="platformequitytransferrequest",
            constraint=models.CheckConstraint(condition=~models.Q(from_holder=models.F("to_holder")), name="platform_equity_transfer_distinct_holders"),
        ),
        migrations.AddConstraint(
            model_name="platformequitytransferrequest",
            constraint=models.CheckConstraint(condition=models.Q(decided_by__isnull=True) | ~models.Q(decided_by=models.F("requested_by")), name="platform_equity_transfer_two_admins"),
        ),
        migrations.AddConstraint(
            model_name="platformequitytransferrequest",
            constraint=models.CheckConstraint(condition=models.Q(shares__gt=0), name="platform_equity_transfer_positive_shares"),
        ),
        migrations.CreateModel(
            name="PlatformEquityDecision",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("decision", models.CharField(choices=[("approved", "تأیید"), ("rejected", "رد")], max_length=12)),
                ("note", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_decisions", to=settings.AUTH_USER_MODEL)),
                ("request", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="decisions", to="marketplace.platformequitytransferrequest")),
            ],
        ),

        migrations.CreateModel(
            name="PlatformEquityInitializationProposal",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("total_shares", models.PositiveBigIntegerField()),
                ("first_shares", models.PositiveBigIntegerField()),
                ("second_shares", models.PositiveBigIntegerField()),
                ("status", models.CharField(choices=[("pending", "در انتظار تأیید"), ("approved", "تأییدشده"), ("rejected", "ردشده")], default="pending", max_length=12)),
                ("note", models.CharField(blank=True, max_length=500)),
                ("decision_note", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("decided_at", models.DateTimeField(blank=True, null=True)),
                ("decided_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_initialization_decisions", to=settings.AUTH_USER_MODEL)),
                ("requested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_initialization_proposals", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(model_name="platformequityinitializationproposal", constraint=models.CheckConstraint(condition=models.Q(total_shares__gt=0), name="equity_proposal_total_positive")),
        migrations.AddConstraint(model_name="platformequityinitializationproposal", constraint=models.CheckConstraint(condition=models.Q(first_shares__gte=0), name="equity_proposal_first_nonnegative")),
        migrations.AddConstraint(model_name="platformequityinitializationproposal", constraint=models.CheckConstraint(condition=models.Q(second_shares__gte=0), name="equity_proposal_second_nonnegative")),
        migrations.AddConstraint(model_name="platformequityinitializationproposal", constraint=models.UniqueConstraint(condition=models.Q(status="pending"), fields=("status",), name="one_pending_equity_initialization")),
        migrations.AddConstraint(model_name="platformequityinitializationproposal", constraint=models.CheckConstraint(condition=models.Q(decided_by__isnull=True) | ~models.Q(decided_by=models.F("requested_by")), name="equity_proposal_two_admins")),
    ]
