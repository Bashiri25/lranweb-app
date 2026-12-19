# Generated for platform commercial controls.
import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="PlatformManagerAccount", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("slot", models.CharField(choices=[("manager_1", "مدیر کل اول"), ("manager_2", "مدیر کل دوم")], max_length=12, unique=True)),
            ("is_active", models.BooleanField(default=True)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("user", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="platform_manager_account", to=settings.AUTH_USER_MODEL)),
        ], options={"verbose_name": "حساب مدیر کل", "verbose_name_plural": "حساب‌های مدیر کل"}),
        migrations.CreateModel(name="CommissionRule", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
            ("scope", models.CharField(choices=[("marketplace", "بازارگاه"), ("services", "خدمات"), ("experts", "خدمات متخصصان"), ("investments", "سرمایه‌گذاری"), ("general", "عمومی")], max_length=20)),
            ("category", models.CharField(default="default", max_length=100)),
            ("rate_percent", models.DecimalField(decimal_places=2, max_digits=5)),
            ("effective_at", models.DateTimeField()),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_commission_rules", to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["scope", "category", "-effective_at"]}),
        migrations.CreateModel(name="SubscriptionPlan", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
            ("code", models.SlugField(max_length=60)), ("title", models.CharField(max_length=120)),
            ("description", models.CharField(blank=True, max_length=500)), ("amount", models.PositiveBigIntegerField()),
            ("currency", models.CharField(default="IRR", max_length=3)), ("billing_period_days", models.PositiveSmallIntegerField(default=30)),
            ("effective_at", models.DateTimeField()), ("is_active", models.BooleanField(default=True)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_subscription_plans", to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["code", "-effective_at"]}),
        migrations.CreateModel(name="DiscountCode", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
            ("code", models.CharField(max_length=40, unique=True)), ("title", models.CharField(blank=True, max_length=120)),
            ("scope", models.CharField(choices=[("marketplace", "خرید از بازارگاه"), ("subscription", "اشتراک"), ("both", "بازارگاه و اشتراک")], default="both", max_length=16)),
            ("discount_type", models.CharField(choices=[("percent", "درصدی"), ("fixed", "مبلغ ثابت")], max_length=10)),
            ("value", models.DecimalField(decimal_places=2, max_digits=12)), ("currency", models.CharField(default="IRR", max_length=3)),
            ("min_order_amount", models.PositiveBigIntegerField(default=0)), ("starts_at", models.DateTimeField()),
            ("expires_at", models.DateTimeField(blank=True, null=True)), ("max_redemptions", models.PositiveIntegerField(blank=True, null=True)),
            ("max_per_user", models.PositiveSmallIntegerField(default=1)), ("is_active", models.BooleanField(default=True)),
            ("created_at", models.DateTimeField(auto_now_add=True)), ("updated_at", models.DateTimeField(auto_now=True)),
            ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_discount_codes", to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-created_at"]}),
        migrations.CreateModel(name="DiscountRedemption", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
            ("target_type", models.CharField(max_length=24)), ("target_reference", models.CharField(max_length=80)),
            ("original_amount", models.PositiveBigIntegerField()), ("discount_amount", models.PositiveBigIntegerField()),
            ("final_amount", models.PositiveBigIntegerField()), ("created_at", models.DateTimeField(auto_now_add=True)),
            ("discount_code", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="redemptions", to="commercial.discountcode")),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="discount_redemptions", to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-created_at"]}),
        migrations.CreateModel(name="CommercialAuditLog", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)), ("action", models.CharField(max_length=40)),
            ("entity_type", models.CharField(max_length=40)), ("entity_id", models.CharField(max_length=80)),
            ("before_data", models.JSONField(blank=True, default=dict)), ("after_data", models.JSONField(blank=True, default=dict)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="commercial_audit_events", to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-created_at"]}),
        migrations.AddConstraint(model_name="commissionrule", constraint=models.UniqueConstraint(fields=("scope", "category", "effective_at"), name="commercial_commission_version_uniq")),
        migrations.AddConstraint(model_name="commissionrule", constraint=models.CheckConstraint(condition=models.Q(("rate_percent__gte", 0), ("rate_percent__lte", 100)), name="commercial_commission_rate_range")),
        migrations.AddIndex(model_name="commissionrule", index=models.Index(fields=["scope", "category", "-effective_at"], name="comm_comm_scope_eff_idx")),
        migrations.AddConstraint(model_name="subscriptionplan", constraint=models.UniqueConstraint(fields=("code", "effective_at"), name="commercial_plan_version_uniq")),
        migrations.AddIndex(model_name="subscriptionplan", index=models.Index(fields=["code", "-effective_at"], name="comm_plan_code_eff_idx")),
        migrations.AddConstraint(model_name="discountcode", constraint=models.CheckConstraint(condition=models.Q(("value__gt", 0)), name="commercial_discount_value_positive")),
        migrations.AddConstraint(model_name="discountcode", constraint=models.CheckConstraint(condition=models.Q(("max_per_user__gte", 1)), name="commercial_discount_user_limit_positive")),
        migrations.AddIndex(model_name="discountcode", index=models.Index(fields=["code", "is_active"], name="comm_disc_code_active_idx")),
        migrations.AddIndex(model_name="discountcode", index=models.Index(fields=["starts_at", "expires_at"], name="comm_disc_dates_idx")),
        migrations.AddIndex(model_name="discountredemption", index=models.Index(fields=["discount_code", "user", "-created_at"], name="comm_redemp_user_idx")),
        migrations.AddIndex(model_name="commercialauditlog", index=models.Index(fields=["entity_type", "entity_id", "-created_at"], name="comm_audit_entity_idx")),
    ]
