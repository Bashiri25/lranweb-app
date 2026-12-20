import uuid
from django.conf import settings
from cryptography.fernet import Fernet, InvalidToken
import base64
import hashlib
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class PlatformManagerAccount(models.Model):
    class Slot(models.TextChoices):
        FIRST = "manager_1", "مدیر کل اول"
        SECOND = "manager_2", "مدیر کل دوم"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="platform_manager_account")
    slot = models.CharField(max_length=12, choices=Slot.choices, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    voting_weight = models.DecimalField(max_digits=7, decimal_places=2, default=1)
    equity_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    class Meta:
        verbose_name = "حساب مدیر کل"
        constraints = [models.CheckConstraint(condition=Q(voting_weight__gte=0) & Q(voting_weight__lte=1000), name="platform_manager_vote_weight_range"), models.CheckConstraint(condition=Q(equity_percent__gte=0) & Q(equity_percent__lte=100), name="platform_manager_equity_range")]
        verbose_name_plural = "حساب‌های مدیر کل"

    def __str__(self):
        return f"{self.get_slot_display()} - {self.user}"



class ManagerDecision(models.Model):
    class Scope(models.TextChoices):
        PLATFORM = "platform", "امور کلان پلتفرم"
        FINANCE = "finance", "امور مالی"
        INVESTMENTS = "investments", "سرمایه‌گذاری"
        COMMERCIAL = "commercial", "امور تجاری"
        OPERATIONS = "operations", "عملیات و منابع انسانی"
        SECURITY = "security", "امنیت و دسترسی"
        PRODUCT = "product", "محصول و توسعه"

    class ApprovalMode(models.TextChoices):
        WEIGHTED = "weighted", "رأی‌گیری وزنی"
        BOTH = "both", "تأیید هر دو مدیر"
        EITHER = "either", "تأیید حداقل یک مدیر"

    class Status(models.TextChoices):
        OPEN = "open", "در انتظار رأی"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"
        EXPIRED = "expired", "منقضی‌شده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    title = models.CharField(max_length=180)
    description = models.TextField(max_length=10000, blank=True)
    scope = models.CharField(max_length=20, choices=Scope.choices, default=Scope.PLATFORM)
    approval_mode = models.CharField(max_length=12, choices=ApprovalMode.choices, default=ApprovalMode.WEIGHTED)
    quorum_percent = models.DecimalField(max_digits=5, decimal_places=2, default=50)
    pass_percent = models.DecimalField(max_digits=5, decimal_places=2, default=50)
    created_by = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, related_name="created_decisions")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    opens_at = models.DateTimeField(default=timezone.now)
    closes_at = models.DateTimeField()
    finalized_at = models.DateTimeField(null=True, blank=True)
    result_summary = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "closes_at"], name="mgr_decision_status_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(quorum_percent__gte=0) & Q(quorum_percent__lte=100), name="mgr_decision_quorum_range"),
            models.CheckConstraint(condition=Q(pass_percent__gte=0) & Q(pass_percent__lte=100), name="mgr_decision_pass_range"),
        ]

    def __str__(self):
        return self.title


class ManagerDecisionVote(models.Model):
    class Choice(models.TextChoices):
        YES = "yes", "موافق"
        NO = "no", "مخالف"
        ABSTAIN = "abstain", "ممتنع"

    decision = models.ForeignKey(ManagerDecision, on_delete=models.PROTECT, related_name="votes")
    manager = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, related_name="decision_votes")
    choice = models.CharField(max_length=8, choices=Choice.choices)
    weight_snapshot = models.DecimalField(max_digits=7, decimal_places=2)
    comment = models.CharField(max_length=1000, blank=True)
    cast_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["cast_at"]
        constraints = [
            models.UniqueConstraint(fields=["decision", "manager"], name="mgr_decision_one_vote"),
            models.CheckConstraint(condition=Q(weight_snapshot__gte=0), name="mgr_vote_weight_nonnegative"),
        ]



class ManagerEquityTransferRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید مدیر دیگر"
        APPROVED = "approved", "انتقال ثبت‌شده در دفتر سهام"
        REJECTED = "rejected", "ردشده"
        CANCELLED = "cancelled", "لغوشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    from_manager = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, related_name="equity_transfer_requests")
    recipient_name = models.CharField(max_length=180)
    recipient_identifier = models.CharField(max_length=180, blank=True)
    equity_percent = models.DecimalField(max_digits=5, decimal_places=2)
    reason = models.TextField(max_length=5000, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="reviewed_equity_transfers")
    review_note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    recipient_holder = models.ForeignKey("EquityHolder", on_delete=models.PROTECT, null=True, blank=True, related_name="incoming_transfer_requests")
    recipient_manager = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="incoming_equity_transfers")
    transfer_kind = models.CharField(max_length=12, choices=[("sale", "فروش"), ("gift", "هدیه"), ("assignment", "واگذاری")], default="assignment")
    consideration_amount = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    consideration_currency = models.CharField(max_length=3, default="IRR")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "-created_at"], name="mgr_equity_status_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(equity_percent__gt=0) & Q(equity_percent__lte=100), name="mgr_equity_percent_range"),
            models.CheckConstraint(condition=(Q(recipient_holder__isnull=False, recipient_manager__isnull=True) | Q(recipient_holder__isnull=True, recipient_manager__isnull=False) | Q(recipient_holder__isnull=True, recipient_manager__isnull=True)), name="mgr_equity_exactly_one_recipient"),
            models.CheckConstraint(condition=Q(consideration_amount__isnull=True) | Q(consideration_amount__gte=0), name="mgr_equity_consideration_nonnegative"),
        ]


class EquityHolder(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=180)
    identifier = models.CharField(max_length=180, unique=True)
    equity_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(condition=Q(equity_percent__gte=0) & Q(equity_percent__lte=100), name="equity_holder_percent_range"),
        ]

    def __str__(self):
        return f"{self.name} ({self.equity_percent}%)"


class ManagerEquityOpeningProposal(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید مدیر دیگر"
        APPROVED = "approved", "تأیید و ثبت‌شده"
        REJECTED = "rejected", "ردشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    proposed_by = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, related_name="equity_opening_proposals")
    manager_one_percent = models.DecimalField(max_digits=5, decimal_places=2)
    manager_two_percent = models.DecimalField(max_digits=5, decimal_places=2)
    reason = models.TextField(max_length=3000, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="reviewed_equity_openings")
    review_note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(manager_one_percent__gte=0) & Q(manager_one_percent__lte=100)
                & Q(manager_two_percent__gte=0) & Q(manager_two_percent__lte=100),
                name="equity_opening_each_share_range",
            ),
            models.CheckConstraint(
                condition=Q(manager_one_percent=100 - F("manager_two_percent")),
                name="equity_opening_total_exactly_100",
            ),
            models.UniqueConstraint(
                fields=["status"], condition=Q(status="pending"),
                name="one_pending_equity_opening_proposal",
            ),
            models.UniqueConstraint(
                fields=["status"], condition=Q(status="approved"),
                name="one_approved_equity_opening_proposal",
            ),
        ]


class EquityLedgerEntry(models.Model):
    class EntryType(models.TextChoices):
        TRANSFER_IN = "transfer_in", "دریافت سهام"
        OPENING_BALANCE = "opening_balance", "ثبت اولیه سهام"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    holder = models.ForeignKey(EquityHolder, on_delete=models.PROTECT, null=True, blank=True, related_name="ledger_entries")
    manager = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="direct_equity_ledger_entries")
    entry_type = models.CharField(max_length=20, choices=EntryType.choices)
    amount_percent = models.DecimalField(max_digits=5, decimal_places=2)
    balance_before = models.DecimalField(max_digits=5, decimal_places=2)
    balance_after = models.DecimalField(max_digits=5, decimal_places=2)
    transfer_request = models.OneToOneField("ManagerEquityTransferRequest", on_delete=models.PROTECT, null=True, blank=True, related_name="ledger_entry")
    source_manager = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="equity_ledger_entries")
    source_balance_before = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    source_balance_after = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="equity_ledger_entries")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(amount_percent__gt=0) & Q(amount_percent__lte=100), name="equity_ledger_amount_range"),
            models.CheckConstraint(condition=(Q(holder__isnull=False, manager__isnull=True) | Q(holder__isnull=True, manager__isnull=False)), name="equity_ledger_exactly_one_owner"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("دفتر سهام فقط‌افزودنی است و قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("سوابق دفتر سهام قابل حذف نیستند.")


class CommissionRule(models.Model):
    class Scope(models.TextChoices):
        MARKETPLACE = "marketplace", "بازارگاه"
        SERVICES = "services", "خدمات"
        EXPERTS = "experts", "خدمات متخصصان"
        INVESTMENTS = "investments", "سرمایه‌گذاری"
        IDEAS = "ideas", "ایده‌ها و فرصت‌ها"
        COMMUNITIES = "communities", "انجمن‌ها و جوامع"
        TEAMS = "teams", "تیم‌ها و همکاری‌ها"
        WORKSPACE = "workspace", "فضای کاری و ابزارها"
        DIGITAL_PRODUCTS = "digital_products", "محصولات دیجیتال"
        ADVERTISING = "advertising", "تبلیغات"
        SUBSCRIPTIONS = "subscriptions", "اشتراک‌ها"
        EVENTS = "events", "رویدادها"
        GENERAL = "general", "عمومی"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    scope = models.CharField(max_length=20, choices=Scope.choices)
    category = models.CharField(max_length=100, default="default")
    rate_percent = models.DecimalField(max_digits=5, decimal_places=2)
    effective_at = models.DateTimeField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_commission_rules")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["scope", "category", "-effective_at"]
        constraints = [
            models.UniqueConstraint(fields=["scope", "category", "effective_at"], name="commercial_commission_version_uniq"),
            models.CheckConstraint(condition=Q(rate_percent__gte=0) & Q(rate_percent__lte=100), name="commercial_commission_rate_range"),
        ]
        indexes = [models.Index(fields=["scope", "category", "-effective_at"], name="comm_comm_scope_eff_idx")]


class SubscriptionPlan(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    code = models.SlugField(max_length=60)
    title = models.CharField(max_length=120)
    description = models.CharField(max_length=500, blank=True)
    amount = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="IRR")
    billing_period_days = models.PositiveSmallIntegerField(default=30)
    # Flexible capabilities and limits configured by platform managers.
    features = models.JSONField(default=dict, blank=True)
    effective_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_subscription_plans")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code", "-effective_at"]
        constraints = [models.UniqueConstraint(fields=["code", "effective_at"], name="commercial_plan_version_uniq")]
        indexes = [models.Index(fields=["code", "-effective_at"], name="comm_plan_code_eff_idx")]


class DiscountCode(models.Model):
    class Scope(models.TextChoices):
        MARKETPLACE = "marketplace", "خرید از بازارگاه"
        SUBSCRIPTION = "subscription", "اشتراک"
        BOTH = "both", "بازارگاه و اشتراک"

    class DiscountType(models.TextChoices):
        PERCENT = "percent", "درصدی"
        FIXED = "fixed", "مبلغ ثابت"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    code = models.CharField(max_length=40, unique=True)
    title = models.CharField(max_length=120, blank=True)
    scope = models.CharField(max_length=16, choices=Scope.choices, default=Scope.BOTH)
    discount_type = models.CharField(max_length=10, choices=DiscountType.choices)
    value = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="IRR")
    min_order_amount = models.PositiveBigIntegerField(default=0)
    starts_at = models.DateTimeField()
    expires_at = models.DateTimeField(null=True, blank=True)
    max_redemptions = models.PositiveIntegerField(null=True, blank=True)
    max_per_user = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_discount_codes")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(value__gt=0), name="commercial_discount_value_positive"),
            models.CheckConstraint(condition=Q(max_per_user__gte=1), name="commercial_discount_user_limit_positive"),
        ]
        indexes = [models.Index(fields=["code", "is_active"], name="comm_disc_code_active_idx"), models.Index(fields=["starts_at", "expires_at"], name="comm_disc_dates_idx")]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)


class DiscountRedemption(models.Model):
    class Status(models.TextChoices):
        RESERVED = "reserved", "رزروشده برای سفارش"
        CONSUMED = "consumed", "مصرف‌شده"
        RELEASED = "released", "آزادشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RESERVED)
    discount_code = models.ForeignKey(DiscountCode, on_delete=models.PROTECT, related_name="redemptions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="discount_redemptions")
    target_type = models.CharField(max_length=24)
    target_reference = models.CharField(max_length=80)
    original_amount = models.PositiveBigIntegerField()
    discount_amount = models.PositiveBigIntegerField()
    final_amount = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["discount_code", "user", "-created_at"], name="comm_redemp_user_idx")]


class CommercialAuditLog(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="commercial_audit_events")
    action = models.CharField(max_length=40)
    entity_type = models.CharField(max_length=40)
    entity_id = models.CharField(max_length=80)
    before_data = models.JSONField(default=dict, blank=True)
    after_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["entity_type", "entity_id", "-created_at"], name="comm_audit_entity_idx")]


class CommissionCharge(models.Model):
    """Immutable commission snapshot for a real non-marketplace financial event."""
    class AllocationStatus(models.TextChoices):
        PENDING = "pending", "در انتظار تخصیص"
        ALLOCATED = "allocated", "تخصیص‌شده"
        BLOCKED = "blocked", "متوقف‌شده برای بررسی"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    rule = models.ForeignKey(CommissionRule, on_delete=models.PROTECT, null=True, blank=True, related_name="charges")
    scope = models.CharField(max_length=20, choices=CommissionRule.Scope.choices)
    category = models.CharField(max_length=100, default="default")
    target_type = models.CharField(max_length=40)
    target_reference = models.CharField(max_length=100)
    currency = models.CharField(max_length=3, default="IRR")
    base_amount = models.PositiveBigIntegerField()
    rate_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    commission_amount = models.PositiveBigIntegerField(default=0)
    assessed_at = models.DateTimeField()
    allocation_status = models.CharField(
        max_length=12, choices=AllocationStatus.choices, default=AllocationStatus.PENDING
    )
    allocation_error = models.CharField(max_length=500, blank=True)
    allocation_attempted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-assessed_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["scope", "target_type", "target_reference"],
                name="commercial_commission_charge_target_uniq",
            ),
            models.CheckConstraint(
                condition=Q(rate_percent__gte=0) & Q(rate_percent__lte=100),
                name="commercial_charge_rate_range",
            ),
        ]
        indexes = [
            models.Index(fields=["scope", "category", "-assessed_at"], name="comm_charge_scope_idx"),
            models.Index(fields=["target_type", "target_reference"], name="comm_charge_target_idx"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("ثبت کمیسیون قطعی است و قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("سوابق کمیسیون قطعی قابل حذف نیستند.")


class FinancialAccount(models.Model):
    """حساب داخلی پلتفرم با موجودی تفکیک‌شده بر اساس ارز."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    code = models.SlugField(max_length=60)
    title = models.CharField(max_length=140)
    currency = models.CharField(max_length=3, default="IRR")
    balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code", "currency"]
        constraints = [
            models.UniqueConstraint(fields=["code", "currency"], name="commercial_fin_account_code_currency_uniq"),
            models.CheckConstraint(condition=Q(balance__gte=0), name="commercial_fin_account_balance_nonnegative"),
        ]

    def __str__(self):
        return f"{self.title} ({self.currency})"


class FinancialTransaction(models.Model):
    class Direction(models.TextChoices):
        IN = "in", "ورودی"
        OUT = "out", "خروجی"

    class Purpose(models.TextChoices):
        CAPITAL = "capital", "آورده سرمایه"
        INVESTMENT = "investment", "سرمایه‌گذاری"
        REVENUE = "revenue", "درآمد"
        EXPENSE = "expense", "هزینه"
        REFUND = "refund", "بازپرداخت"
        PAYOUT = "payout", "تسویه و پرداخت"
        OTHER = "other", "سایر"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید مدیر دیگر"
        APPROVED = "approved", "ثبت‌شده در دفتر مالی"
        REJECTED = "rejected", "ردشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    account = models.ForeignKey(FinancialAccount, on_delete=models.PROTECT, related_name="transactions")
    direction = models.CharField(max_length=3, choices=Direction.choices)
    purpose = models.CharField(max_length=12, choices=Purpose.choices, default=Purpose.OTHER)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    description = models.CharField(max_length=500)
    external_reference = models.CharField(max_length=160, blank=True)
    initiated_by = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, related_name="initiated_financial_transactions")
    reviewed_by = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="reviewed_financial_transactions")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    review_note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "-created_at"], name="comm_fin_tx_status_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="commercial_fin_tx_amount_positive"),
            models.UniqueConstraint(fields=["account", "external_reference"], condition=~Q(external_reference=""), name="commercial_fin_tx_external_ref_uniq"),
        ]


class FinancialLedgerEntry(models.Model):
    """دفتر مالی تغییرناپذیر؛ هر تراکنش تأییدشده دقیقاً یک سطر دارد."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    transaction = models.OneToOneField(FinancialTransaction, on_delete=models.PROTECT, related_name="ledger_entry")
    account = models.ForeignKey(FinancialAccount, on_delete=models.PROTECT, related_name="ledger_entries")
    direction = models.CharField(max_length=3, choices=FinancialTransaction.Direction.choices)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    balance_before = models.DecimalField(max_digits=20, decimal_places=2)
    balance_after = models.DecimalField(max_digits=20, decimal_places=2)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="financial_ledger_entries")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["account", "-created_at"], name="comm_fin_ledger_acc_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="commercial_fin_ledger_amount_positive"),
            models.CheckConstraint(condition=Q(balance_before__gte=0) & Q(balance_after__gte=0), name="commercial_fin_ledger_balances_nonnegative"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("دفتر مالی فقط‌افزودنی است و قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("سوابق دفتر مالی قابل حذف نیستند.")


class ManagerCommissionAllocation(models.Model):
    """Immutable snapshot of each manager's share in a realized commission."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    commission_charge = models.ForeignKey(CommissionCharge, on_delete=models.PROTECT, related_name="manager_allocations")
    manager = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, related_name="commission_allocations")
    share_percent = models.DecimalField(max_digits=5, decimal_places=2)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=3)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["commission_charge", "manager"], name="mgr_commission_allocation_unique"),
            models.CheckConstraint(condition=Q(share_percent__gte=0) & Q(share_percent__lte=100), name="mgr_commission_share_range"),
            models.CheckConstraint(condition=Q(amount__gte=0), name="mgr_commission_amount_nonnegative"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("سهم قطعی کمیسیون قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("سوابق سهم کمیسیون قابل حذف نیستند.")


class EquityHolderCommissionAllocation(models.Model):
    """Immutable commission ownership snapshot allocated to a non-manager equity holder."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    commission_charge = models.ForeignKey(CommissionCharge, on_delete=models.PROTECT, related_name="holder_allocations")
    holder = models.ForeignKey(EquityHolder, on_delete=models.PROTECT, related_name="commission_allocations")
    share_percent = models.DecimalField(max_digits=5, decimal_places=2)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=3)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["commission_charge", "holder"], name="holder_commission_allocation_unique"),
            models.CheckConstraint(condition=Q(share_percent__gte=0) & Q(share_percent__lte=100), name="holder_commission_share_range"),
            models.CheckConstraint(condition=Q(amount__gte=0), name="holder_commission_amount_nonnegative"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("سهم قطعی کمیسیون سهام‌دار قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("سوابق سهم کمیسیون سهام‌دار قابل حذف نیستند.")


class ManagerCommissionPayoutRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در صف پرداخت"
        PROCESSING = "processing", "در حال واریز"
        PAID = "paid", "واریزشده"
        FAILED = "failed", "ناموفق"
        CANCELLED = "cancelled", "لغوشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    manager = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, related_name="commission_payout_requests")
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=3, default="IRR")
    beneficiary_name = models.CharField(max_length=180)
    destination_iban = models.CharField(max_length=512)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    provider_reference = models.CharField(max_length=160, blank=True)
    failure_reason = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["manager", "status", "-created_at"], name="mgr_payout_status_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="mgr_payout_amount_positive"),
            models.UniqueConstraint(
                fields=["provider_reference"],
                condition=~Q(provider_reference=""),
                name="mgr_payout_provider_ref_uniq",
            ),
        ]

    @staticmethod
    def _iban_cipher():
        configured = getattr(settings, "PAYOUT_ENCRYPTION_KEY", "")
        if configured:
            key = configured.encode("ascii")
        else:
            digest = hashlib.sha256((settings.SECRET_KEY + "|payout-iban-v1").encode("utf-8")).digest()
            key = base64.urlsafe_b64encode(digest)
        return Fernet(key)

    def get_decrypted_iban(self):
        if not self.destination_iban:
            return ""
        try:
            return self._iban_cipher().decrypt(self.destination_iban.encode("ascii")).decode("utf-8")
        except (InvalidToken, ValueError, UnicodeDecodeError):
            # Legacy plaintext rows are read only until the encryption migration runs.
            return self.destination_iban

    def save(self, *args, **kwargs):
        if self.pk:
            old = type(self).objects.get(pk=self.pk)
            immutable = ("manager_id", "amount", "currency", "beneficiary_name", "destination_iban")
            if any(getattr(old, field) != getattr(self, field) for field in immutable):
                raise ValueError("مشخصات اصلی درخواست برداشت قابل تغییر نیست.")
        normalized = self.destination_iban.replace(" ", "").upper()
        try:
            self._iban_cipher().decrypt(normalized.encode("ascii"))
        except (InvalidToken, ValueError, UnicodeEncodeError):
            self.destination_iban = self._iban_cipher().encrypt(normalized.encode("utf-8")).decode("ascii")
        self.currency = self.currency.upper()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("سوابق درخواست برداشت قابل حذف نیستند.")


class EmployeeSalaryExpense(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید مدیر دیگر"
        APPROVED = "approved", "تأییدشده و کسرشده از درآمد"
        REJECTED = "rejected", "ردشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    employee_name = models.CharField(max_length=180)
    employee_reference = models.CharField(max_length=120, blank=True)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=3, default="IRR")
    salary_period_start = models.DateField()
    salary_period_end = models.DateField()
    payment_reference = models.CharField(max_length=160, blank=True)
    note = models.TextField(max_length=2000, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    proposed_by = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, related_name="proposed_salary_expenses")
    reviewed_by = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="reviewed_salary_expenses")
    review_note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-salary_period_end", "-created_at"]
        indexes = [models.Index(fields=["currency", "status", "salary_period_end"], name="employee_salary_pool_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="employee_salary_amount_positive"),
            models.CheckConstraint(condition=Q(salary_period_end__gte=F("salary_period_start")), name="employee_salary_period_valid"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            old = type(self).objects.get(pk=self.pk)
            immutable = ("employee_name", "employee_reference", "amount", "currency",
                         "salary_period_start", "salary_period_end", "payment_reference", "proposed_by_id")
            if any(getattr(old, field) != getattr(self, field) for field in immutable):
                raise ValueError("اطلاعات اصلی هزینه حقوق پس از ثبت قابل تغییر نیست.")
        self.currency = self.currency.upper()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("سوابق هزینه حقوق قابل حذف نیستند.")

class EmployeeSalaryExpenseAllocation(models.Model):
    """Immutable snapshot assigning an approved payroll expense to owners."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    expense = models.ForeignKey(EmployeeSalaryExpense, on_delete=models.PROTECT, related_name="owner_allocations")
    manager = models.ForeignKey(PlatformManagerAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="salary_expense_allocations")
    holder = models.ForeignKey(EquityHolder, on_delete=models.PROTECT, null=True, blank=True, related_name="salary_expense_allocations")
    share_percent = models.DecimalField(max_digits=5, decimal_places=2)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=3)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=(Q(manager__isnull=False, holder__isnull=True) | Q(manager__isnull=True, holder__isnull=False)), name="salary_alloc_exactly_one_owner"),
            models.CheckConstraint(condition=Q(share_percent__gt=0) & Q(share_percent__lte=100), name="salary_alloc_share_range"),
            models.CheckConstraint(condition=Q(amount__gte=0), name="salary_alloc_amount_nonnegative"),
            models.UniqueConstraint(fields=["expense", "manager"], condition=Q(manager__isnull=False), name="salary_alloc_expense_manager_uniq"),
            models.UniqueConstraint(fields=["expense", "holder"], condition=Q(holder__isnull=False), name="salary_alloc_expense_holder_uniq"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("تخصیص قطعی هزینه حقوق قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("سوابق تخصیص هزینه حقوق قابل حذف نیستند.")

