import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator

phone_validator = RegexValidator(regex=r"^\+?[0-9]{10,15}$", message="شماره تلفن معتبر نیست.")

class UserRole(models.TextChoices):
    IDEA_OWNER = "idea_owner", "ایده‌پرداز"
    SPECIALIST = "specialist", "متخصص"
    INVESTOR = "investor", "سرمایه‌گذار"
    EDUCATOR = "educator", "مدرس"
    SELLER = "seller", "فروشنده"

class User(AbstractUser):
    class ProfileVisibility(models.TextChoices):
        PUBLIC = "public", "عمومی"
        FOLLOWERS = "followers", "فقط دنبال‌کنندگان"
        PRIVATE = "private", "خصوصی"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    email = models.EmailField(blank=True)
    phone_number = models.CharField(max_length=16, blank=True, null=True, unique=True, validators=[phone_validator])
    phone_verified = models.BooleanField(default=False)
    display_name = models.CharField(max_length=120, blank=True)
    headline = models.CharField(max_length=140, blank=True, default="")
    bio = models.CharField(max_length=500, blank=True, default="")
    skills = models.CharField(max_length=240, blank=True, default="")
    profile_visibility = models.CharField(max_length=12, choices=ProfileVisibility.choices, default=ProfileVisibility.PUBLIC)
    city = models.CharField(max_length=100, blank=True)
    auto_join_city_groups = models.BooleanField(default=False)
    allow_personalized_recommendations = models.BooleanField(default=False)
    roles = models.JSONField(default=list, blank=True)
    is_profile_complete = models.BooleanField(default=False)
    auth_token_version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.display_name or self.username

    def clean(self):
        super().clean()
        allowed = {role.value for role in UserRole}
        if not isinstance(self.roles, list) or any(role not in allowed for role in self.roles):
            from django.core.exceptions import ValidationError
            raise ValidationError({"roles": "نقش‌های انتخاب‌شده معتبر نیستند."})

class PhoneVerification(models.Model):
    # کد خام ذخیره نمی‌شود؛ فقط هش وابسته به کلید محرمانه سرور نگهداری می‌شود.
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="phone_verifications")
    phone_number = models.CharField(max_length=16, validators=[phone_validator])
    code_digest = models.CharField(max_length=64)
    purpose = models.CharField(max_length=20, default="verification")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "created_at"])]


class PasswordLoginAttemptState(models.Model):
    """Persistent account-keyed cooldown state without storing submitted usernames."""
    identifier_digest = models.CharField(max_length=64, unique=True)
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    consecutive_lockouts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["locked_until"], name="pwd_login_lock_idx")]


class LoginOTPAttemptState(models.Model):
    """Persistent per-account cooldown state for login OTP abuse prevention."""
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="login_otp_attempt_state"
    )
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    consecutive_lockouts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "وضعیت محدودیت کد ورود یک‌بارمصرف"
        verbose_name_plural = "وضعیت محدودیت کد ورود یک‌بارمصرف"


class SecurityAuditEventQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValueError("Security audit events are append-only.")

    def delete(self):
        raise ValueError("Security audit events cannot be deleted.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValueError("Security audit events are append-only.")

    def bulk_create(self, objs, **kwargs):
        raise ValueError("Create security audit events individually with request attribution.")


class SecurityAuditEvent(models.Model):
    objects = SecurityAuditEventQuerySet.as_manager()

    """ثبت رویدادهای امنیتی حساب؛ اطلاعات حساس و توکن‌ها هرگز ذخیره نمی‌شوند."""
    class EventType(models.TextChoices):
        PASSWORD_RESET = "password_reset", "بازیابی رمز"
        PHONE_VERIFIED = "phone_verified", "تأیید تلفن"
        OTP_LOGIN = "otp_login", "ورود با کد یک‌بارمصرف"
        OTP_LOGIN_FAILED = "otp_login_failed", "تلاش ناموفق ورود با کد یک‌بارمصرف"
        PASSWORD_LOGIN_FAILED = "password_login_failed", "تلاش ناموفق ورود با رمز عبور"
        GOOGLE_LOGIN = "google_login", "ورود با گوگل"
        GOOGLE_LINKED = "google_linked", "اتصال حساب گوگل"
        LOGOUT = "logout", "خروج"
        LOGOUT_ALL = "logout_all", "خروج از همه نشست‌ها"
        SESSION_REVOKED = "session_revoked", "لغو نشست"
        NEW_DEVICE_LOGIN = "new_device_login", "ورود از دستگاه جدید"
        DEVICE_REVOKED = "device_revoked", "غیرفعال‌سازی دستگاه"
        PASSWORD_CHANGED = "password_changed", "تغییر رمز عبور"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name="security_events")
    event_type = models.CharField(max_length=32, choices=EventType.choices)
    success = models.BooleanField(default=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "-created_at"]),
                   models.Index(fields=["event_type", "-created_at"])]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValueError("Security audit events are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Security audit events cannot be deleted.")


class UserConnection(models.Model):
    """درخواست ارتباط دوطرفه میان دو حساب کاربری."""
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار"
        ACCEPTED = "accepted", "پذیرفته‌شده"
        REJECTED = "rejected", "ردشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_connection_requests")
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_connection_requests")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(fields=["requester", "recipient"], name="unique_user_connection_pair"),
            models.CheckConstraint(condition=~models.Q(requester=models.F("recipient")), name="connection_users_must_differ"),
        ]



class UserRating(models.Model):
    """A reasoned peer review, permitted only between mutually connected users."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    connection = models.ForeignKey(UserConnection, on_delete=models.PROTECT, related_name="ratings")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="given_ratings")
    subject = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_ratings")
    score = models.PositiveSmallIntegerField()
    reason = models.CharField(max_length=1000)
    response = models.CharField(max_length=1000, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    is_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["author", "subject"], name="unique_user_peer_rating"),
            models.CheckConstraint(condition=models.Q(score__gte=1, score__lte=5), name="user_rating_score_1_to_5"),
            models.CheckConstraint(condition=~models.Q(author=models.F("subject")), name="user_rating_users_differ"),
        ]
        indexes = [models.Index(fields=["subject", "is_hidden", "-created_at"], name="user_rating_public_idx")]




class UserRatingReport(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        UPHELD = "upheld", "گزارش تأیید شد و نظر مخفی شد"
        DISMISSED = "dismissed", "گزارش رد شد"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    rating = models.ForeignKey(UserRating, on_delete=models.PROTECT, related_name="reports")
    reporter = models.ForeignKey(User, on_delete=models.PROTECT, related_name="rating_reports_submitted")
    reason = models.CharField(max_length=1000)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    reviewer = models.ForeignKey(
        User, on_delete=models.PROTECT, null=True, blank=True,
        related_name="rating_reports_reviewed",
    )
    review_note = models.CharField(max_length=1000, blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["rating", "reporter"], name="unique_rating_reporter"),
        ]
        indexes = [
            models.Index(fields=["status", "created_at"], name="rating_report_queue_idx"),
        ]


class UserRatingReportAppeal(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار رسیدگی"
        CONFIRMED = "confirmed", "مخفی‌سازی تأیید شد"
        OVERTURNED = "overturned", "مخفی‌سازی لغو شد"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    report = models.OneToOneField(UserRatingReport, on_delete=models.PROTECT, related_name="appeal")
    appellant = models.ForeignKey(User, on_delete=models.PROTECT, related_name="rating_report_appeals")
    body = models.CharField(max_length=2000)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    reviewer = models.ForeignKey(
        User, on_delete=models.PROTECT, null=True, blank=True,
        related_name="rating_report_appeals_reviewed",
    )
    review_note = models.CharField(max_length=1000, blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [
            models.Index(fields=["status", "created_at"], name="rating_appeal_queue_idx"),
        ]


class UserRatingModerationAuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValueError("Rating moderation audit records are immutable.")

    def delete(self):
        raise ValueError("Rating moderation audit records cannot be deleted.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValueError("Rating moderation audit records are immutable.")

    def bulk_create(self, objs, **kwargs):
        raise ValueError("Create rating moderation audit records individually.")


class UserRatingModerationAudit(models.Model):
    objects = UserRatingModerationAuditQuerySet.as_manager()

    class Action(models.TextChoices):
        REPORTED = "reported", "گزارش ثبت شد"
        REPORT_REVIEWED = "report_reviewed", "گزارش بررسی شد"
        APPEALED = "appealed", "اعتراض ثبت شد"
        APPEAL_REVIEWED = "appeal_reviewed", "اعتراض بررسی شد"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    report = models.ForeignKey(UserRatingReport, on_delete=models.PROTECT, related_name="audit_events")
    actor = models.ForeignKey(User, on_delete=models.PROTECT, related_name="rating_moderation_actions")
    action = models.CharField(max_length=24, choices=Action.choices)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [
            models.Index(fields=["report", "-created_at"], name="rating_moderation_audit_idx"),
        ]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValueError("Rating moderation audit records are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Rating moderation audit records cannot be deleted.")


class GoogleIdentity(models.Model):
    """A verified Google subject linked to exactly one local account."""
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="google_identity"
    )
    subject = models.CharField(max_length=255, unique=True)
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["email"], name="google_identity_email_idx")]




class UserDevice(models.Model):
    """A client-generated opaque device identifier; not a hardware fingerprint or proof of identity."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="devices")
    device_id = models.UUIDField()
    device_name = models.CharField(max_length=80, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-last_seen_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "device_id"], name="unique_account_device_id"),
        ]
        indexes = [models.Index(fields=["user", "is_active", "-last_seen_at"], name="acct_device_active_idx")]


class UserSession(models.Model):
    """Server-side revocation record for one login session, independent of the device."""
    session_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="auth_sessions")
    device = models.ForeignKey(
        UserDevice, null=True, blank=True, on_delete=models.SET_NULL, related_name="sessions"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_active", "-created_at"], name="acct_session_active_idx"),
        ]


