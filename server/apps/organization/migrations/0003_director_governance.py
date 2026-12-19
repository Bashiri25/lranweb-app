import django.core.validators
import django.db.models.deletion
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("organization", "0002_internalusage_nullable_costs"),
        ("ideas", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="organizationmember",
            name="is_director",
            field=models.BooleanField(default=False, verbose_name="مدیر مجموعه"),
        ),
        migrations.CreateModel(
            name="DirectorInvestment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("amount", models.PositiveBigIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("proposed_equity_percent", models.DecimalField(blank=True, decimal_places=4, max_digits=7, null=True, validators=[django.core.validators.MinValueValidator(Decimal("0.0001")), django.core.validators.MaxValueValidator(Decimal("100.0000"))])),
                ("terms", models.TextField(blank=True)),
                ("status", models.CharField(choices=[("draft", "پیش‌نویس"), ("submitted", "ارسال‌شده"), ("accepted", "پذیرفته‌شده"), ("rejected", "ردشده"), ("withdrawn", "پس‌گرفته‌شده")], default="draft", max_length=12)),
                ("submitted_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("idea", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="director_investments", to="ideas.idea")),
                ("investor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="personal_investments", to="organization.organizationmember")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="director_investments", to="organization.organization")),
            ],
            options={"verbose_name": "سرمایه‌گذاری شخصی مدیر", "verbose_name_plural": "سرمایه‌گذاری‌های شخصی مدیران", "ordering": ("-created_at",)},
        ),
        migrations.CreateModel(
            name="ShareTransferRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("percentage", models.DecimalField(decimal_places=2, max_digits=5, validators=[django.core.validators.MinValueValidator(Decimal("0.01")), django.core.validators.MaxValueValidator(Decimal("100.00"))])),
                ("reason", models.TextField(max_length=1000)),
                ("status", models.CharField(choices=[("pending", "در انتظار تأیید مدیر دیگر"), ("approved", "تأیید و اجراشده"), ("rejected", "ردشده"), ("cancelled", "لغوشده")], default="pending", max_length=12)),
                ("review_note", models.CharField(blank=True, max_length=500)),
                ("effective_on", models.DateField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="share_transfer_requests", to="organization.organization")),
                ("recipient", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="received_share_transfers", to="organization.organizationmember")),
                ("requester", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="share_transfer_requests", to="organization.organizationmember")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reviewed_share_transfers", to=settings.AUTH_USER_MODEL)),
                ("source_share", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transfer_requests", to="organization.equityshare")),
            ],
            options={"verbose_name": "درخواست انتقال سهام", "verbose_name_plural": "درخواست‌های انتقال سهام", "ordering": ("-created_at",)},
        ),
        migrations.CreateModel(
            name="OrganizationRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("request_type", models.CharField(choices=[("leave", "مرخصی"), ("expense", "درخواست هزینه"), ("equipment", "تجهیزات"), ("access", "دسترسی سامانه"), ("profile", "اصلاح مشخصات"), ("other", "سایر")], default="other", max_length=16)),
                ("subject", models.CharField(max_length=180)),
                ("description", models.TextField(max_length=5000)),
                ("status", models.CharField(choices=[("pending", "در انتظار بررسی"), ("approved", "تأییدشده"), ("rejected", "ردشده"), ("cancelled", "لغوشده")], default="pending", max_length=12)),
                ("review_note", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="requests", to="organization.organization")),
                ("requester", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="requests", to="organization.organizationmember")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reviewed_organization_requests", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "درخواست کارمند", "verbose_name_plural": "درخواست‌های کارکنان", "ordering": ("-created_at",)},
        ),
    ]
