import uuid
from django.conf import settings
from django.db import models


class SupportTicket(models.Model):
    class Kind(models.TextChoices):
        SUPPORT = "support", "درخواست پشتیبانی"
        BUG = "bug", "گزارش خطا"
        REPORT = "report", "گزارش تخلف یا مشکل"
        FEEDBACK = "feedback", "نظر و پیشنهاد"
        ACCOUNT = "account", "مشکل حساب کاربری"
        PAYMENT = "payment", "مشکل پرداخت و مالی"
        OTHER = "other", "سایر موارد"

    class Priority(models.TextChoices):
        LOW = "low", "عادی"
        NORMAL = "normal", "متوسط"
        HIGH = "high", "مهم"
        URGENT = "urgent", "فوری"

    class Status(models.TextChoices):
        OPEN = "open", "جدید"
        IN_PROGRESS = "in_progress", "در حال بررسی"
        WAITING_USER = "waiting_user", "منتظر پاسخ کاربر"
        RESOLVED = "resolved", "پاسخ داده‌شده"
        CLOSED = "closed", "بسته‌شده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="support_tickets")
    assigned_manager = models.ForeignKey("commercial.PlatformManagerAccount", on_delete=models.PROTECT, null=True, blank=True, related_name="assigned_support_tickets")
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.SUPPORT)
    subject = models.CharField(max_length=180)
    description = models.TextField(max_length=10000)
    reported_conversation = models.ForeignKey(
        "messaging.Conversation", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="moderation_reports",
    )
    reported_message = models.ForeignKey(
        "messaging.Message", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="moderation_reports",
    )
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="moderation_cases_against",
    )
    report_category = models.CharField(max_length=32, blank=True, default="")
    reported_message_body_snapshot = models.TextField(max_length=5000, blank=True, default="")
    reported_message_sender_snapshot = models.CharField(max_length=150, blank=True, default="")
    reported_message_created_at_snapshot = models.DateTimeField(null=True, blank=True)
    reported_conversation_snapshot = models.JSONField(default=dict, blank=True)
    decision = models.CharField(
        max_length=24,
        choices=[
            ("no_violation", "تخلفی احراز نشد"),
            ("warning", "اخطار"),
            ("content_removed", "حذف محتوا"),
            ("referred", "ارجاع برای بررسی بیشتر"),
        ],
        blank=True, default="",
    )
    decision_note = models.TextField(max_length=3000, blank=True, default="")
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="moderation_decisions_made",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    last_message_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_message_at", "-created_at"]
        indexes = [models.Index(fields=["status", "priority", "-last_message_at"], name="support_ticket_queue_idx"), models.Index(fields=["user", "-created_at"], name="support_ticket_user_idx")]

    def __str__(self):
        return self.subject


class SupportTicketMessage(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="support_ticket_messages")
    body = models.TextField(max_length=10000)
    is_internal = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [models.Index(fields=["ticket", "is_internal", "created_at"], name="support_message_thread_idx")]

    def __str__(self):
        return f"پاسخ به {self.ticket.subject}"



class ModerationAuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValueError("Moderation audit records are append-only.")

    def delete(self):
        raise ValueError("Moderation audit records cannot be deleted.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValueError("Moderation audit records are append-only.")

    def bulk_create(self, objs, **kwargs):
        raise ValueError("Create moderation audit records individually for actor attribution.")


class ModerationAuditLog(models.Model):
    objects = ModerationAuditQuerySet.as_manager()
    class Action(models.TextChoices):
        EVIDENCE_VIEWED = "evidence_viewed", "مشاهده مستندات پرونده"
        DECISION_RECORDED = "decision_recorded", "ثبت رأی داوری"
        TICKET_UPDATED = "ticket_updated", "تغییر وضعیت پرونده"
        APPEAL_SUBMITTED = "appeal_submitted", "ثبت اعتراض به رأی"
        APPEAL_REVIEWED = "appeal_reviewed", "رسیدگی به اعتراض"

    ticket = models.ForeignKey(SupportTicket, on_delete=models.PROTECT, related_name="moderation_audit_logs")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="moderation_audit_actions")
    action = models.CharField(max_length=24, choices=Action.choices)
    conversation = models.ForeignKey(
        "messaging.Conversation", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="moderation_audit_logs",
    )
    message = models.ForeignKey(
        "messaging.Message", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="moderation_audit_logs",
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [
            models.Index(fields=["ticket", "-created_at"], name="moderation_audit_ticket_idx"),
            models.Index(fields=["actor", "-created_at"], name="moderation_audit_actor_idx"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Moderation audit records are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Moderation audit records cannot be deleted.")



class ModerationAppeal(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار رسیدگی"
        CONFIRMED = "confirmed", "رأی قبلی تأیید شد"
        OVERTURNED = "overturned", "رأی قبلی نقض شد"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    ticket = models.OneToOneField(
        SupportTicket, on_delete=models.PROTECT, related_name="appeal"
    )
    appellant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="moderation_appeals",
    )
    body = models.TextField(max_length=3000)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="moderation_appeals_reviewed",
    )
    review_note = models.TextField(max_length=3000, blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [
            models.Index(fields=["status", "created_at"], name="moderation_appeal_queue_idx"),
        ]

    def __str__(self):
        return f"اعتراض به پرونده {self.ticket.public_id}"


class ModerationStaffAccess(models.Model):
    """Manager-assigned, least-privilege access for trust and safety staff."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="moderation_staff_access",
    )
    is_active = models.BooleanField(default=True)
    can_request_sanctions = models.BooleanField(default=True)
    max_duration_minutes = models.PositiveIntegerField(default=1440)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="moderation_staff_assignments",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(max_duration_minutes__gte=1)
                & models.Q(max_duration_minutes__lte=43200),
                name="moderation_staff_duration_limit",
            ),
        ]


class ModerationStaffAuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValueError("Moderation staff audit records are append-only.")

    def delete(self):
        raise ValueError("Moderation staff audit records cannot be deleted.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValueError("Moderation staff audit records are append-only.")

    def bulk_create(self, objs, **kwargs):
        raise ValueError("Create moderation staff audit records individually for actor attribution.")


class ModerationStaffAuditLog(models.Model):
    objects = ModerationStaffAuditQuerySet.as_manager()
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    staff_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="moderation_staff_audit_events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="moderation_staff_audit_actions")
    action = models.CharField(max_length=24)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["staff_user", "-created_at"], name="mod_staff_audit_user_idx")]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Moderation staff audit records are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Moderation staff audit records cannot be deleted.")



class AccountUserReport(models.Model):
    class Category(models.TextChoices):
        IMPERSONATION = "impersonation", "جعل هویت"
        SCAM = "scam", "کلاهبرداری"
        SPAM = "spam", "هرزنامه"
        HARASSMENT = "harassment", "آزار و تهدید"
        FAKE_PROFILE = "fake_profile", "اطلاعات هویتی جعلی"
        OTHER = "other", "سایر موارد"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        CONFIRMED = "confirmed", "گزارش تأیید شد"
        DISMISSED = "dismissed", "گزارش رد شد"
        DUPLICATE = "duplicate", "گزارش تکراری"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="account_user_reports_submitted",
    )
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="account_user_reports_received",
    )
    category = models.CharField(max_length=20, choices=Category.choices)
    reason = models.TextField(max_length=3000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="account_user_reports_reviewed",
    )
    review_note = models.CharField(max_length=1000, blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["reporter", "target_user"], condition=models.Q(status="pending"), name="unique_pending_acct_report"),
            models.CheckConstraint(condition=~models.Q(reporter=models.F("target_user")), name="account_report_users_differ"),
        ]
        indexes = [
            models.Index(fields=["status", "created_at"], name="acct_user_report_queue_idx"),
            models.Index(fields=["target_user", "status"], name="acct_user_report_target_idx"),
        ]


class AccountUserReportAuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValueError("Account user report audit records are append-only.")

    def delete(self):
        raise ValueError("Account user report audit records cannot be deleted.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValueError("Account user report audit records are append-only.")

    def bulk_create(self, objs, **kwargs):
        raise ValueError("Create account user report audit records individually.")


class AccountUserReportAuditLog(models.Model):
    class Action(models.TextChoices):
        SUBMITTED = "submitted", "گزارش ثبت شد"
        REVIEWED = "reviewed", "گزارش بررسی شد"

    objects = AccountUserReportAuditQuerySet.as_manager()
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    report = models.ForeignKey(AccountUserReport, on_delete=models.PROTECT, related_name="audit_logs")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="account_user_report_audit_actions",
    )
    action = models.CharField(max_length=16, choices=Action.choices)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["report", "-created_at"], name="acct_user_report_audit_idx")]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValueError("Account user report audit records are append-only.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Account user report audit records cannot be deleted.")


class AccountSanction(models.Model):
    source_report = models.ForeignKey(
        AccountUserReport, on_delete=models.PROTECT, null=True, blank=True,
        related_name="sanctions",
    )

    class Kind(models.TextChoices):
        TEMPORARY = "temporary", "محدودیت موقت"
        PERMANENT = "permanent", "مسدودسازی دائمی"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید مدیر دوم"
        ACTIVE = "active", "اعمال‌شده"
        REJECTED = "rejected", "ردشده"
        REVOKED = "revoked", "لغوشده پس از اعتراض"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="account_sanctions",
    )
    kind = models.CharField(max_length=12, choices=Kind.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    reason = models.TextField(max_length=3000)
    starts_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="account_sanctions_requested",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="account_sanctions_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="account_sanctions_revoked",
    )
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["target_user", "status"], name="account_sanction_user_idx"),
            models.Index(fields=["status", "created_at"], name="account_sanction_queue_idx"),
        ]

    @property
    def is_effective(self):
        from django.utils import timezone
        now = timezone.now()
        return (
            self.status == self.Status.ACTIVE
            and self.starts_at is not None
            and self.starts_at <= now
            and (self.expires_at is None or self.expires_at > now)
        )


class AccountSanctionAppeal(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار رسیدگی"
        UPHELD = "upheld", "محدودیت تأیید شد"
        OVERTURNED = "overturned", "محدودیت لغو شد"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    sanction = models.OneToOneField(
        AccountSanction, on_delete=models.PROTECT, related_name="appeal"
    )
    appellant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="account_sanction_appeals",
    )
    body = models.TextField(max_length=3000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="account_sanction_appeals_reviewed",
    )
    review_note = models.TextField(max_length=3000, blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [
            models.Index(fields=["status", "created_at"], name="sanction_appeal_queue_idx"),
        ]


class AccountSanctionAuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValueError("Account sanction audit records are append-only.")

    def delete(self):
        raise ValueError("Account sanction audit records cannot be deleted.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValueError("Account sanction audit records are append-only.")

    def bulk_create(self, objs, **kwargs):
        raise ValueError("Create account sanction audit records individually for actor attribution.")


class AccountSanctionAuditLog(models.Model):
    objects = AccountSanctionAuditQuerySet.as_manager()
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    sanction = models.ForeignKey(
        AccountSanction, on_delete=models.PROTECT, related_name="audit_logs"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="account_sanction_audit_actions",
    )
    action = models.CharField(max_length=32)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [
            models.Index(fields=["sanction", "-created_at"], name="sanction_audit_case_idx"),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Account sanction audit records are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Account sanction audit records cannot be deleted.")
