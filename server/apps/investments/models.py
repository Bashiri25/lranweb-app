import uuid
from django.conf import settings
from django.db import models
from apps.ideas.models import Idea

class InvestmentProposal(models.Model):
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
