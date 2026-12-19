import uuid
from decimal import Decimal
from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models, transaction
from django.db.models import Sum
from django.utils import timezone



def validate_percentage_capacity(queryset, percentage, effective_from, effective_to, field_name="percentage"):
    """مجموع سهم‌های دارای بازه زمانی هم‌پوشان را در تمام نقاط شروع کنترل می‌کند."""
    if not effective_from or percentage is None:
        return
    upper_bound = effective_to or date.max
    rows = list(queryset.filter(
        effective_from__lte=upper_bound,
    ).filter(
        models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=effective_from)
    ).values("percentage", "effective_from", "effective_to"))
    checkpoints = {effective_from}
    checkpoints.update(
        row["effective_from"] for row in rows
        if effective_from < row["effective_from"] <= upper_bound
    )
    for checkpoint in sorted(checkpoints):
        active_total = sum(
            (row["percentage"] for row in rows
             if row["effective_from"] <= checkpoint
             and (row["effective_to"] is None or row["effective_to"] >= checkpoint)),
            Decimal("0"),
        )
        if active_total + percentage > Decimal("100"):
            raise ValidationError({field_name: "مجموع سهم‌های هم‌پوشان در هیچ بازه‌ای نباید بیشتر از ۱۰۰ درصد شود."})


class Organization(models.Model):
    """پروفایل سازمان مالک پلتفرم؛ می‌تواند مستقل از حساب‌های کاربران باشد."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=180, verbose_name="نام مجموعه")
    slug = models.SlugField(max_length=100, unique=True)
    currency = models.CharField(max_length=3, default="IRR", verbose_name="واحد پول")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "مجموعه"
        verbose_name_plural = "مجموعه‌ها"
        ordering = ("name",)

    def __str__(self):
        return self.name


class OrganizationMember(models.Model):
    class MemberType(models.TextChoices):
        FOUNDER = "founder", "مؤسس"
        EMPLOYEE = "employee", "کارمند"
        CONTRACTOR = "contractor", "همکار قراردادی"
        PARTNER = "partner", "شریک"

    class Status(models.TextChoices):
        ACTIVE = "active", "فعال"
        ON_LEAVE = "on_leave", "مرخصی"
        SUSPENDED = "suspended", "تعلیق‌شده"
        ENDED = "ended", "پایان همکاری"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="members")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organization_memberships")
    member_type = models.CharField(max_length=16, choices=MemberType.choices, default=MemberType.EMPLOYEE)
    position = models.CharField(max_length=120, blank=True, verbose_name="سمت")
    is_director = models.BooleanField(default=False, verbose_name="مدیر مجموعه")
    department = models.CharField(max_length=120, blank=True, verbose_name="واحد")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    joined_on = models.DateField(default=timezone.localdate)
    ended_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "عضو مجموعه"
        verbose_name_plural = "اعضای مجموعه"
        constraints = [
            models.UniqueConstraint(fields=("organization", "user"), name="org_member_user_unique"),
        ]
        ordering = ("organization", "joined_on")

    def clean(self):
        super().clean()
        if self.ended_on and self.ended_on < self.joined_on:
            raise ValidationError({"ended_on": "تاریخ پایان همکاری نمی‌تواند قبل از تاریخ شروع باشد."})
        if self.status == self.Status.ENDED and not self.ended_on:
            raise ValidationError({"ended_on": "برای همکاری پایان‌یافته، تاریخ پایان لازم است."})
        if self.is_director and self.status == self.Status.ACTIVE and self.organization_id:
            active_directors = OrganizationMember.objects.filter(
                organization_id=self.organization_id,
                is_director=True,
                status=self.Status.ACTIVE,
            )
            if self.pk:
                active_directors = active_directors.exclude(pk=self.pk)
            if active_directors.count() >= 2:
                raise ValidationError({"is_director": "هر مجموعه حداکثر دو مدیر فعال دارد."})

    def save(self, *args, **kwargs):
        with transaction.atomic():
            Organization.objects.select_for_update().get(pk=self.organization_id)
            self.full_clean()
            return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user} - {self.organization}"


class EquityShare(models.Model):
    """سهم مالکیت؛ مستقل از حقوق و سهم سود."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="equity_shares")
    member = models.ForeignKey(OrganizationMember, on_delete=models.PROTECT, related_name="equity_shares")
    percentage = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=(MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("100.00"))),
        verbose_name="درصد مالکیت",
    )
    effective_from = models.DateField(verbose_name="تاریخ شروع اعتبار")
    effective_to = models.DateField(null=True, blank=True, verbose_name="تاریخ پایان اعتبار")
    agreement_reference = models.CharField(max_length=180, blank=True, verbose_name="مرجع توافق/قرارداد")
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recorded_equity_shares")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "سهم مالکیت"
        verbose_name_plural = "سهام مالکیت"
        ordering = ("organization", "effective_from", "member")

    def clean(self):
        super().clean()
        if self.member_id and self.organization_id and self.member.organization_id != self.organization_id:
            raise ValidationError({"member": "عضو انتخاب‌شده متعلق به این مجموعه نیست."})
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": "تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد."})
        if self.organization_id and self.effective_from:
            overlapping = EquityShare.objects.filter(organization_id=self.organization_id)
            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)
            validate_percentage_capacity(overlapping, self.percentage, self.effective_from, self.effective_to)

    def save(self, *args, **kwargs):
        with transaction.atomic():
            Organization.objects.select_for_update().get(pk=self.organization_id)
            self.full_clean()
            return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.member} - {self.percentage}%"


class ProfitShareRule(models.Model):
    """قاعده تقسیم سود؛ می‌تواند برای کل مجموعه یا یک پروژه باشد."""
    class Scope(models.TextChoices):
        ORGANIZATION = "organization", "کل مجموعه"
        PROJECT = "project", "پروژه مشخص"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="profit_share_rules")
    member = models.ForeignKey(OrganizationMember, on_delete=models.PROTECT, related_name="profit_share_rules")
    scope = models.CharField(max_length=16, choices=Scope.choices, default=Scope.ORGANIZATION)
    project_code = models.CharField(max_length=100, blank=True)
    percentage = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=(MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("100.00"))),
    )
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    agreement_reference = models.CharField(max_length=180, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recorded_profit_rules")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "قاعده سهم سود"
        verbose_name_plural = "قواعد سهم سود"
        ordering = ("organization", "scope", "project_code", "effective_from")

    def clean(self):
        super().clean()
        if self.member_id and self.organization_id and self.member.organization_id != self.organization_id:
            raise ValidationError({"member": "عضو انتخاب‌شده متعلق به این مجموعه نیست."})
        if self.scope == self.Scope.PROJECT and not self.project_code:
            raise ValidationError({"project_code": "برای سهم سود پروژه‌ای، شناسه پروژه لازم است."})
        if self.scope == self.Scope.ORGANIZATION and self.project_code:
            raise ValidationError({"project_code": "سهم سود کل مجموعه نباید شناسه پروژه داشته باشد."})
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": "تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد."})
        if self.organization_id and self.effective_from:
            overlapping = ProfitShareRule.objects.filter(
                organization_id=self.organization_id, scope=self.scope,
                project_code=self.project_code,
            )
            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)
            validate_percentage_capacity(overlapping, self.percentage, self.effective_from, self.effective_to)

    def save(self, *args, **kwargs):
        with transaction.atomic():
            Organization.objects.select_for_update().get(pk=self.organization_id)
            self.full_clean()
            return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.member} - {self.percentage}%"


class Compensation(models.Model):
    class PayType(models.TextChoices):
        MONTHLY = "monthly", "ماهانه"
        HOURLY = "hourly", "ساعتی"
        ONE_TIME = "one_time", "مقطوع"

    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="compensations")
    member = models.ForeignKey(OrganizationMember, on_delete=models.PROTECT, related_name="compensations")
    pay_type = models.CharField(max_length=16, choices=PayType.choices)
    amount = models.PositiveBigIntegerField(validators=(MinValueValidator(1),), verbose_name="مبلغ")
    currency = models.CharField(max_length=3, default="IRR")
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    agreement_reference = models.CharField(max_length=180, blank=True)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recorded_compensations")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "حقوق و دستمزد"
        verbose_name_plural = "حقوق و دستمزد"
        ordering = ("-effective_from",)

    def clean(self):
        super().clean()
        if self.member_id and self.organization_id and self.member.organization_id != self.organization_id:
            raise ValidationError({"member": "عضو انتخاب‌شده متعلق به این مجموعه نیست."})
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": "تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد."})


class InternalServiceUsage(models.Model):
    class Status(models.TextChoices):
        RECORDED = "recorded", "ثبت‌شده"
        APPROVED = "approved", "تأییدشده"
        CANCELLED = "cancelled", "لغوشده"

    class ChargeType(models.TextChoices):
        INCLUDED = "included", "رایگان داخلی"
        AT_COST = "at_cost", "به قیمت تمام‌شده"
        DISCOUNTED = "discounted", "با تخفیف داخلی"
        PAID = "paid", "پرداخت‌شده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="internal_service_usages")
    beneficiary = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="internal_service_usages")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recorded_internal_usages")
    service_code = models.CharField(max_length=100, verbose_name="کد خدمت")
    description = models.CharField(max_length=240, blank=True)
    reference = models.CharField(max_length=180, blank=True, help_text="شناسه سفارش، پروژه یا منبع استفاده")
    retail_value = models.PositiveBigIntegerField(null=True, blank=True, default=None, verbose_name="ارزش عادی خدمت")
    internal_cost = models.PositiveBigIntegerField(null=True, blank=True, default=None, verbose_name="هزینه تمام‌شده داخلی")
    charged_amount = models.PositiveBigIntegerField(default=0, verbose_name="مبلغ دریافت‌شده")
    currency = models.CharField(max_length=3, default="IRR")
    charge_type = models.CharField(max_length=16, choices=ChargeType.choices, default=ChargeType.INCLUDED)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.RECORDED)
    used_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "استفاده داخلی از خدمت"
        verbose_name_plural = "استفاده داخلی از خدمات"
        ordering = ("-used_at",)
        indexes = (models.Index(fields=("organization", "service_code", "used_at"), name="org_usage_service_idx"),)

    def clean(self):
        super().clean()
        if self.charge_type == self.ChargeType.INCLUDED and self.charged_amount:
            raise ValidationError({"charged_amount": "استفاده رایگان داخلی نباید مبلغ دریافتی داشته باشد."})
        if self.charged_amount > self.retail_value and self.retail_value:
            raise ValidationError({"charged_amount": "مبلغ دریافتی نمی‌تواند از ارزش عادی خدمت بیشتر باشد."})


class OrganizationFinancialEntry(models.Model):
    class EntryType(models.TextChoices):
        INCOME = "income", "درآمد"
        EXPENSE = "expense", "هزینه"

    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="financial_entries")
    entry_type = models.CharField(max_length=8, choices=EntryType.choices)
    category = models.CharField(max_length=100)
    description = models.CharField(max_length=240)
    amount = models.PositiveBigIntegerField(validators=(MinValueValidator(1),))
    currency = models.CharField(max_length=3, default="IRR")
    occurred_on = models.DateField(default=timezone.localdate)
    reference = models.CharField(max_length=180, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recorded_organization_entries")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "ثبت مالی مجموعه"
        verbose_name_plural = "ثبت‌های مالی مجموعه"
        ordering = ("-occurred_on", "-created_at")


class OrganizationAuditEvent(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="audit_events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organization_audit_events")
    action = models.CharField(max_length=40)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=100)
    summary = models.CharField(max_length=240, blank=True)
    changes = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "رویداد مدیریتی مجموعه"
        verbose_name_plural = "رویدادهای مدیریتی مجموعه"
        ordering = ("-created_at",)
        indexes = (models.Index(fields=("organization", "-created_at"), name="org_audit_created_idx"),)


class DirectorInvestment(models.Model):
    """پیشنهاد سرمایه‌گذاری شخصی مدیر؛ ثبت آن به معنی پرداخت یا انتقال مالکیت نیست."""
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        SUBMITTED = "submitted", "ارسال‌شده"
        ACCEPTED = "accepted", "پذیرفته‌شده"
        REJECTED = "rejected", "ردشده"
        WITHDRAWN = "withdrawn", "پس‌گرفته‌شده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="director_investments")
    investor = models.ForeignKey(OrganizationMember, on_delete=models.PROTECT, related_name="personal_investments")
    idea = models.ForeignKey("ideas.Idea", on_delete=models.PROTECT, related_name="director_investments")
    amount = models.PositiveBigIntegerField(validators=(MinValueValidator(1),))
    currency = models.CharField(max_length=3, default="IRR")
    proposed_equity_percent = models.DecimalField(max_digits=7, decimal_places=4, null=True, blank=True,
        validators=(MinValueValidator(Decimal("0.0001")), MaxValueValidator(Decimal("100.0000"))))
    terms = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "سرمایه‌گذاری شخصی مدیر"
        verbose_name_plural = "سرمایه‌گذاری‌های شخصی مدیران"
        ordering = ("-created_at",)

    def clean(self):
        super().clean()
        if self.investor_id and self.organization_id and self.investor.organization_id != self.organization_id:
            raise ValidationError({"investor": "مدیر انتخاب‌شده متعلق به این مجموعه نیست."})
        if self.investor_id and not self.investor.is_director:
            raise ValidationError({"investor": "فقط مدیران مجموعه می‌توانند این نوع پیشنهاد را ثبت کنند."})


class ShareTransferRequest(models.Model):
    """درخواست انتقال سهم که فقط با تأیید مدیر دیگر نهایی می‌شود."""
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید مدیر دیگر"
        APPROVED = "approved", "تأیید و اجراشده"
        REJECTED = "rejected", "ردشده"
        CANCELLED = "cancelled", "لغوشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="share_transfer_requests")
    source_share = models.ForeignKey(EquityShare, on_delete=models.PROTECT, related_name="transfer_requests")
    requester = models.ForeignKey(OrganizationMember, on_delete=models.PROTECT, related_name="share_transfer_requests")
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="received_share_transfers")
    percentage = models.DecimalField(max_digits=5, decimal_places=2,
        validators=(MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("100.00"))))
    reason = models.TextField(max_length=1000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="reviewed_share_transfers")
    review_note = models.CharField(max_length=500, blank=True)
    effective_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "درخواست انتقال سهام"
        verbose_name_plural = "درخواست‌های انتقال سهام"
        ordering = ("-created_at",)

    def clean(self):
        super().clean()
        if self.requester_id and not self.requester.is_director:
            raise ValidationError({"requester": "فقط مدیران مجموعه می‌توانند درخواست انتقال سهام مدیریتی ثبت کنند."})
        if self.requester_id and self.source_share_id and self.source_share.member_id != self.requester_id:
            raise ValidationError({"source_share": "فقط مالک سهم می‌تواند انتقال آن را درخواست کند."})
        if self.organization_id and self.source_share_id and self.source_share.organization_id != self.organization_id:
            raise ValidationError({"source_share": "سهم متعلق به این مجموعه نیست."})
        if self.percentage is not None and self.source_share_id and self.percentage > self.source_share.percentage:
            raise ValidationError({"percentage": "مقدار انتقال از سهم موجود بیشتر است."})
        if self.recipient_id and not self.recipient.is_active:
            raise ValidationError({"recipient": "حساب دریافت‌کننده فعال نیست."})
        if self.requester_id and self.recipient_id and self.requester.user_id == self.recipient_id:
            raise ValidationError({"recipient": "انتقال سهم به خودتان امکان‌پذیر نیست."})


class OrganizationRequest(models.Model):
    """درخواست کارکنان؛ همه مدیران فعال آن را در صندوق درخواست‌ها می‌بینند."""
    class RequestType(models.TextChoices):
        LEAVE = "leave", "مرخصی"
        EXPENSE = "expense", "درخواست هزینه"
        EQUIPMENT = "equipment", "تجهیزات"
        ACCESS = "access", "دسترسی سامانه"
        PROFILE = "profile", "اصلاح مشخصات"
        OTHER = "other", "سایر"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"
        CANCELLED = "cancelled", "لغوشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="requests")
    requester = models.ForeignKey(OrganizationMember, on_delete=models.PROTECT, related_name="requests")
    request_type = models.CharField(max_length=16, choices=RequestType.choices, default=RequestType.OTHER)
    subject = models.CharField(max_length=180)
    description = models.TextField(max_length=5000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="reviewed_organization_requests")
    review_note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "درخواست کارمند"
        verbose_name_plural = "درخواست‌های کارکنان"
        ordering = ("-created_at",)

    def clean(self):
        super().clean()
        if self.requester_id and self.organization_id and self.requester.organization_id != self.organization_id:
            raise ValidationError({"requester": "درخواست‌دهنده عضو این مجموعه نیست."})
