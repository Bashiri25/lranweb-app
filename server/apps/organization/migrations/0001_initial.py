import django.core.validators
import django.db.models.deletion
import django.utils.timezone
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="Organization",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("name", models.CharField(max_length=180, verbose_name="نام مجموعه")),
                ("slug", models.SlugField(max_length=100, unique=True)),
                ("currency", models.CharField(default="IRR", max_length=3, verbose_name="واحد پول")),
                ("is_active", models.BooleanField(default=True, verbose_name="فعال")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"verbose_name": "مجموعه", "verbose_name_plural": "مجموعه‌ها", "ordering": ("name",)},
        ),
        migrations.CreateModel(
            name="OrganizationMember",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("member_type", models.CharField(choices=[("founder", "مؤسس"), ("employee", "کارمند"), ("contractor", "همکار قراردادی"), ("partner", "شریک")], default="employee", max_length=16)),
                ("position", models.CharField(blank=True, max_length=120, verbose_name="سمت")),
                ("department", models.CharField(blank=True, max_length=120, verbose_name="واحد")),
                ("status", models.CharField(choices=[("active", "فعال"), ("on_leave", "مرخصی"), ("suspended", "تعلیق‌شده"), ("ended", "پایان همکاری")], default="active", max_length=16)),
                ("joined_on", models.DateField(default=django.utils.timezone.localdate)),
                ("ended_on", models.DateField(blank=True, null=True)),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="members", to="organization.organization")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="organization_memberships", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "عضو مجموعه", "verbose_name_plural": "اعضای مجموعه", "ordering": ("organization", "joined_on")},
        ),
        migrations.AddConstraint(
            model_name="organizationmember",
            constraint=models.UniqueConstraint(fields=("organization", "user"), name="org_member_user_unique"),
        ),
        migrations.CreateModel(
            name="EquityShare",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("percentage", models.DecimalField(decimal_places=2, max_digits=5, validators=[django.core.validators.MinValueValidator(Decimal("0.01")), django.core.validators.MaxValueValidator(Decimal("100.00"))], verbose_name="درصد مالکیت")),
                ("effective_from", models.DateField(verbose_name="تاریخ شروع اعتبار")),
                ("effective_to", models.DateField(blank=True, null=True, verbose_name="تاریخ پایان اعتبار")),
                ("agreement_reference", models.CharField(blank=True, max_length=180, verbose_name="مرجع توافق/قرارداد")),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("member", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="equity_shares", to="organization.organizationmember")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="equity_shares", to="organization.organization")),
                ("recorded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="recorded_equity_shares", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "سهم مالکیت", "verbose_name_plural": "سهام مالکیت", "ordering": ("organization", "effective_from", "member")},
        ),
        migrations.CreateModel(
            name="ProfitShareRule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("scope", models.CharField(choices=[("organization", "کل مجموعه"), ("project", "پروژه مشخص")], default="organization", max_length=16)),
                ("project_code", models.CharField(blank=True, max_length=100)),
                ("percentage", models.DecimalField(decimal_places=2, max_digits=5, validators=[django.core.validators.MinValueValidator(Decimal("0.01")), django.core.validators.MaxValueValidator(Decimal("100.00"))])),
                ("effective_from", models.DateField()),
                ("effective_to", models.DateField(blank=True, null=True)),
                ("agreement_reference", models.CharField(blank=True, max_length=180)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("member", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="profit_share_rules", to="organization.organizationmember")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="profit_share_rules", to="organization.organization")),
                ("recorded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="recorded_profit_rules", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "قاعده سهم سود", "verbose_name_plural": "قواعد سهم سود", "ordering": ("organization", "scope", "project_code", "effective_from")},
        ),
        migrations.CreateModel(
            name="Compensation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("pay_type", models.CharField(choices=[("monthly", "ماهانه"), ("hourly", "ساعتی"), ("one_time", "مقطوع")], max_length=16)),
                ("amount", models.PositiveBigIntegerField(validators=[django.core.validators.MinValueValidator(1)], verbose_name="مبلغ")),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("effective_from", models.DateField()),
                ("effective_to", models.DateField(blank=True, null=True)),
                ("agreement_reference", models.CharField(blank=True, max_length=180)),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("member", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="compensations", to="organization.organizationmember")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="compensations", to="organization.organization")),
                ("recorded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="recorded_compensations", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "حقوق و دستمزد", "verbose_name_plural": "حقوق و دستمزد", "ordering": ("-effective_from",)},
        ),
        migrations.CreateModel(
            name="InternalServiceUsage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("service_code", models.CharField(max_length=100, verbose_name="کد خدمت")),
                ("description", models.CharField(blank=True, max_length=240)),
                ("reference", models.CharField(blank=True, help_text="شناسه سفارش، پروژه یا منبع استفاده", max_length=180)),
                ("retail_value", models.PositiveBigIntegerField(default=0, verbose_name="ارزش عادی خدمت")),
                ("internal_cost", models.PositiveBigIntegerField(default=0, verbose_name="هزینه تمام‌شده داخلی")),
                ("charged_amount", models.PositiveBigIntegerField(default=0, verbose_name="مبلغ دریافت‌شده")),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("charge_type", models.CharField(choices=[("included", "رایگان داخلی"), ("at_cost", "به قیمت تمام‌شده"), ("discounted", "با تخفیف داخلی"), ("paid", "پرداخت‌شده")], default="included", max_length=16)),
                ("status", models.CharField(choices=[("recorded", "ثبت‌شده"), ("approved", "تأییدشده"), ("cancelled", "لغوشده")], default="recorded", max_length=16)),
                ("used_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("beneficiary", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="internal_service_usages", to=settings.AUTH_USER_MODEL)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="internal_service_usages", to="organization.organization")),
                ("recorded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="recorded_internal_usages", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "استفاده داخلی از خدمت", "verbose_name_plural": "استفاده داخلی از خدمات", "ordering": ("-used_at",)},
        ),
        migrations.AddIndex(
            model_name="internalserviceusage",
            index=models.Index(fields=["organization", "service_code", "used_at"], name="org_usage_service_idx"),
        ),
        migrations.CreateModel(
            name="OrganizationFinancialEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("entry_type", models.CharField(choices=[("income", "درآمد"), ("expense", "هزینه")], max_length=8)),
                ("category", models.CharField(max_length=100)),
                ("description", models.CharField(max_length=240)),
                ("amount", models.PositiveBigIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("occurred_on", models.DateField(default=django.utils.timezone.localdate)),
                ("reference", models.CharField(blank=True, max_length=180)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="financial_entries", to="organization.organization")),
                ("recorded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="recorded_organization_entries", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "ثبت مالی مجموعه", "verbose_name_plural": "ثبت‌های مالی مجموعه", "ordering": ("-occurred_on", "-created_at")},
        ),
        migrations.CreateModel(
            name="OrganizationAuditEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=40)),
                ("model_name", models.CharField(max_length=100)),
                ("object_id", models.CharField(max_length=100)),
                ("summary", models.CharField(blank=True, max_length=240)),
                ("changes", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="organization_audit_events", to=settings.AUTH_USER_MODEL)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="audit_events", to="organization.organization")),
            ],
            options={"verbose_name": "رویداد مدیریتی مجموعه", "verbose_name_plural": "رویدادهای مدیریتی مجموعه", "ordering": ("-created_at",)},
        ),
        migrations.AddIndex(
            model_name="organizationauditevent",
            index=models.Index(fields=["organization", "-created_at"], name="org_audit_created_idx"),
        ),
    ]
