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
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    email = models.EmailField(blank=True)
    phone_number = models.CharField(max_length=16, blank=True, null=True, unique=True, validators=[phone_validator])
    phone_verified = models.BooleanField(default=False)
    display_name = models.CharField(max_length=120, blank=True)
    city = models.CharField(max_length=100, blank=True)
    auto_join_city_groups = models.BooleanField(default=False)
    allow_personalized_recommendations = models.BooleanField(default=False)
    roles = models.JSONField(default=list, blank=True)
    is_profile_complete = models.BooleanField(default=False)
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


class SecurityAuditEvent(models.Model):
    """ثبت رویدادهای امنیتی حساب؛ اطلاعات حساس و توکن‌ها هرگز ذخیره نمی‌شوند."""
    class EventType(models.TextChoices):
        PASSWORD_RESET = "password_reset", "بازیابی رمز"
        PHONE_VERIFIED = "phone_verified", "تأیید تلفن"
        OTP_LOGIN = "otp_login", "ورود با کد یک‌بارمصرف"
        PASSWORD_LOGIN = "password_login", "ورود با رمز عبور"
        PLATFORM_ADMIN_PASSWORD_CHALLENGE = "admin_pw_challenge", "درخواست ورود مدیر پلتفرم"
        PLATFORM_ADMIN_LOGIN_SUCCESS = "admin_login_success", "ورود موفق مدیر پلتفرم"
        PLATFORM_ADMIN_LOGIN_FAILED = "admin_login_failed", "ورود ناموفق مدیر پلتفرم"
        PLATFORM_ADMIN_PROFILE_UPDATED = "admin_profile_updated", "به‌روزرسانی پروفایل مدیر پلتفرم"
        LOGOUT = "logout", "خروج"
        LOGOUT_ALL = "logout_all", "خروج از همه نشست‌ها"
        SESSION_REVOKED = "session_revoked", "لغو نشست"
        EQUITY_INITIALIZATION_PROPOSED = "equity_initialization_proposed", "پیشنهاد مقداردهی اولیه سهام"
        EQUITY_INITIALIZATION_DECIDED = "equity_initialization_decided", "تصمیم درباره مقداردهی اولیه سهام"
        EQUITY_INITIALIZED = "equity_initialized", "مقداردهی اولیه دفتر سهام"
        EQUITY_TRANSFER_CREATED = "equity_transfer_created", "ثبت درخواست انتقال سهام"
        EQUITY_TRANSFER_DECIDED = "equity_transfer_decided", "تصمیم درباره انتقال سهام"
        EMPLOYEE_REQUEST_SUBMITTED = "employee_request_submitted", "ثبت درخواست کارمند"
        EMPLOYEE_REQUEST_DECIDED = "employee_request_decided", "تصمیم درباره درخواست کارمند"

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


class UserSession(models.Model):
    """A revocable, server-side session shared by access and refresh tokens."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="active_sessions")
    refresh_jti = models.CharField(max_length=255, blank=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "revoked_at"], name="accounts_us_user_revoke_idx"),
            models.Index(fields=["user", "-created_at"], name="accounts_us_user_created_idx"),
        ]


class PlatformAdminMessage(models.Model):
    """Private, append-only direct messages exchanged only by the two active platform admins."""
    sender = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="platform_admin_messages_sent"
    )
    recipient = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="platform_admin_messages_received"
    )
    body = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["sender", "recipient", "created_at"], name="acc_padmin_msg_sender_idx"),
            models.Index(fields=["recipient", "read_at"], name="acc_padmin_msg_recipient_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(sender=models.F("recipient")),
                name="acc_padmin_msg_no_self",
            ),
        ]

    def clean(self):
        super().clean()
        from apps.marketplace.models import PlatformAdminAccount
        if self.sender_id == self.recipient_id:
            raise ValidationError("ارسال پیام به خود امکان‌پذیر نیست.")
        active_admin_ids = set(PlatformAdminAccount.objects.filter(
            is_active=True
        ).values_list("user_id", flat=True))
        if self.sender_id not in active_admin_ids or self.recipient_id not in active_admin_ids:
            raise ValidationError("پیام خصوصی فقط میان دو مدیر اصلی فعال مجاز است.")

    def save(self, *args, **kwargs):
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).values(
                "sender_id", "recipient_id", "body", "created_at"
            ).first()
            if original and any(
                original[field] != getattr(self, field)
                for field in ("sender_id", "recipient_id", "body", "created_at")
            ):
                raise ValidationError("متن و طرفین پیام مدیریتی قابل تغییر نیستند.")
        else:
            self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("پیام‌های مدیریتی قابل حذف نیستند.")
