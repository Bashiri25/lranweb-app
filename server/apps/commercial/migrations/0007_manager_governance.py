from decimal import Decimal
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0006_expand_commission_scopes"),
    ]

    operations = [
        migrations.RemoveField(model_name="subscriptionplan", name="voting_enabled"),
        migrations.RemoveField(model_name="subscriptionplan", name="voting_weight"),
        migrations.RemoveField(model_name="subscriptionplan", name="voting_scopes"),
        migrations.RemoveField(model_name="subscriptionplan", name="votes_per_period"),
        migrations.RemoveField(model_name="subscriptionplan", name="vote_period_days"),
        migrations.AddField(
            model_name="platformmanageraccount",
            name="voting_weight",
            field=models.DecimalField(decimal_places=2, default=Decimal("1"), max_digits=7),
        ),
        migrations.CreateModel(
            name="ManagerDecision",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=__import__("uuid").uuid4, editable=False, unique=True)),
                ("title", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True, max_length=10000)),
                ("scope", models.CharField(choices=[
                    ("platform", "امور کلان پلتفرم"), ("finance", "امور مالی"),
                    ("investments", "سرمایه‌گذاری"), ("commercial", "امور تجاری"),
                    ("operations", "عملیات و منابع انسانی"), ("security", "امنیت و دسترسی"),
                    ("product", "محصول و توسعه"),
                ], default="platform", max_length=20)),
                ("approval_mode", models.CharField(choices=[
                    ("weighted", "رأی‌گیری وزنی"), ("both", "تأیید هر دو مدیر"),
                    ("either", "تأیید حداقل یک مدیر"),
                ], default="weighted", max_length=12)),
                ("quorum_percent", models.DecimalField(decimal_places=2, default=Decimal("50"), max_digits=5)),
                ("pass_percent", models.DecimalField(decimal_places=2, default=Decimal("50"), max_digits=5)),
                ("status", models.CharField(choices=[
                    ("open", "در انتظار رأی"), ("approved", "تأییدشده"),
                    ("rejected", "ردشده"), ("expired", "منقضی‌شده"),
                ], default="open", max_length=12)),
                ("opens_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("closes_at", models.DateTimeField()),
                ("finalized_at", models.DateTimeField(blank=True, null=True)),
                ("result_summary", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_decisions", to="commercial.platformmanageraccount")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="ManagerDecisionVote",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("choice", models.CharField(choices=[("yes", "موافق"), ("no", "مخالف"), ("abstain", "ممتنع")], max_length=8)),
                ("weight_snapshot", models.DecimalField(decimal_places=2, max_digits=7)),
                ("comment", models.CharField(blank=True, max_length=1000)),
                ("cast_at", models.DateTimeField(auto_now=True)),
                ("decision", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="votes", to="commercial.managerdecision")),
                ("manager", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="decision_votes", to="commercial.platformmanageraccount")),
            ],
            options={"ordering": ["cast_at"]},
        ),
        migrations.AddConstraint(
            model_name="managerdecision",
            constraint=models.CheckConstraint(condition=models.Q(("quorum_percent__gte", 0), ("quorum_percent__lte", 100), _connector="AND"), name="mgr_decision_quorum_range"),
        ),
        migrations.AddConstraint(
            model_name="managerdecision",
            constraint=models.CheckConstraint(condition=models.Q(("pass_percent__gte", 0), ("pass_percent__lte", 100), _connector="AND"), name="mgr_decision_pass_range"),
        ),
        migrations.AddConstraint(
            model_name="managerdecisionvote",
            constraint=models.UniqueConstraint(fields=("decision", "manager"), name="mgr_decision_one_vote"),
        ),
        migrations.AddConstraint(
            model_name="managerdecisionvote",
            constraint=models.CheckConstraint(condition=models.Q(("weight_snapshot__gte", 0)), name="mgr_vote_weight_nonnegative"),
        ),
        migrations.AddIndex(
            model_name="managerdecision",
            index=models.Index(fields=["status", "closes_at"], name="mgr_decision_status_idx"),
        ),
    ]
