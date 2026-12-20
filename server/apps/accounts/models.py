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
        PLATFORM_ADMIN_PASSWORD_CHALLENGE = "admin_pw_challenge", "درخواست ورود مدیر پلتفرم"
        PLATFORM_ADMIN_LOGIN_SUCCESS = "admin_login_success", "ورود موفق مدیر پلتفرم"
        PLATFORM_ADMIN_LOGIN_FAILED = "admin_login_failed", "ورود ناموفق مدیر پلتفرم"
        LOGOUT = "logout", "خروج"
        LOGOUT_ALL = "logout_all", "خروج از همه نشست‌ها"
        SESSION_REVOKED = "session_revoked", "لغو نشست"
        EQUITY_INITIALIZED = "equity_initialized", "مقداردهی اولیه سهام پلتفرم"
        EQUITY_TRANSFER_CREATED = "equity_transfer_created", "ثبت درخواست انتقال سهام"
        EQUITY_TRANSFER_DECIDED = "equity_transfer_decided", "تعیین تکلیف انتقال سهام"
        EMPLOYEE_REQUEST_SUBMITTED = "employee_request_submitted", "ثبت درخواست کارکنان"
        EMPLOYEE_REQUEST_DECIDED = "employee_request_decided", "تعیین تکلیف درخواست کارکنان"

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
        if self.pk and SecurityAuditEvent.objects.filter(pk=self.pk).exists():
            raise RuntimeError("Security audit events are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Security audit events cannot be deleted.")
