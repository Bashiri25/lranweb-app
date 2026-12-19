import uuid
from django.conf import settings
from django.db import models
from apps.ideas.models import Idea

class InvestmentProposal(models.Model):
    """مدل‌های سرمایه‌گذاری؛ تغییر این بخش، گردش ساخت migration را فعال نگه می‌دارد."""
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        SUBMITTED = "submitted", "ارسال‌شده"
        UNDER_REVIEW = "under_review", "در حال بررسی"
        ACCEPTED = "accepted", "پذیرفته‌شده"
        REJECTED = "rejected", "ردشده"
        WITHDRAWN = "withdrawn", "پس‌گرفته‌شده"
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    idea = models.ForeignKey(Idea, on_delete=models.PROTECT, related_name="investment_proposals")
    proposer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="investment_proposals")
    amount = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="IRR")
    equity_percent = models.DecimalField(max_digits=7, decimal_places=4, null=True, blank=True)
    terms = models.TextField(blank=True)
    status = models.CharField(max_length=14, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class EquityHolder(models.Model):
    """ثبت داخلی جدول سهام؛ به‌تنهایی سند حقوقی مالکیت نیست."""
    idea = models.ForeignKey(Idea, on_delete=models.CASCADE, related_name="equity_holders")
    holder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="equity_positions")
    shares = models.PositiveBigIntegerField()
    share_class = models.CharField(max_length=40, default="ordinary")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="equity_records_created")
    recorded_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=300, blank=True)
    class Meta:
        ordering = ["-recorded_at"]

class EquityChange(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    idea = models.ForeignKey(Idea, on_delete=models.CASCADE, related_name="equity_changes")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    holder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="equity_changes")
    change_amount = models.BigIntegerField()
    reason = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)


class InvestmentCampaign(models.Model):
    """تنظیمات جذب سرمایه یک ایده؛ این مدل پرداخت یا مالکیت حقوقی ایجاد نمی‌کند."""
    idea = models.OneToOneField(Idea, on_delete=models.CASCADE, related_name="investment_campaign")
    target_amount = models.PositiveBigIntegerField()
    minimum_contribution = models.PositiveBigIntegerField(default=1)
    maximum_contribution = models.PositiveBigIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.target_amount < 1:
            raise ValidationError({"target_amount": "هدف مالی باید بیشتر از صفر باشد."})
        if self.minimum_contribution < 1:
            raise ValidationError({"minimum_contribution": "حداقل مشارکت باید بیشتر از صفر باشد."})
        if self.maximum_contribution is not None and self.maximum_contribution < self.minimum_contribution:
            raise ValidationError({"maximum_contribution": "حداکثر مشارکت نباید کمتر از حداقل باشد."})


class InvestmentProposalEvent(models.Model):
    proposal = models.ForeignKey(InvestmentProposal, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    from_status = models.CharField(max_length=14, choices=InvestmentProposal.Status.choices)
    to_status = models.CharField(max_length=14, choices=InvestmentProposal.Status.choices)
    note = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class EquityTransfer(models.Model):
    """A share transfer requires recipient consent and idea-owner approval."""
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        COMPLETED = "completed", "تکمیل‌شده"
        REJECTED = "rejected", "ردشده"
        CANCELLED = "cancelled", "لغوشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    idea = models.ForeignKey(Idea, on_delete=models.PROTECT, related_name="equity_transfers")
    from_holder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="equity_transfers_sent")
    to_holder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="equity_transfers_received")
    shares = models.PositiveBigIntegerField()
    note = models.CharField(max_length=300, blank=True)
    recipient_approved = models.BooleanField(default=False)
    owner_approved = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=~models.Q(from_holder=models.F("to_holder")), name="equity_transfer_distinct_holders"),
            models.CheckConstraint(condition=models.Q(shares__gt=0), name="equity_transfer_positive_shares"),
        ]
