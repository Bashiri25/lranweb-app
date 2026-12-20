import logging

from .models import SecurityAuditEvent

logger = logging.getLogger(__name__)


def record_security_event(request, event_type, *, user=None, success=True, details=None):
    """ثبت حداقلی رویداد؛ رمز، OTP و JWT در این جدول ذخیره نمی‌شوند.

    عمداً X-Forwarded-For را مستقیم نمی‌خوانیم؛ این هدر بدون پیکربندی
    reverse-proxy مورد اعتماد قابل جعل است. در این حالت REMOTE_ADDR
    ممکن است IP پراکسی باشد، اما قابل جعل توسط درخواست‌کننده نیست.
    """
    ip = request.META.get("REMOTE_ADDR")
    try:
        SecurityAuditEvent.objects.create(
            user=user or (request.user if request.user.is_authenticated else None),
            event_type=event_type,
            success=success,
            ip_address=ip or None,
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:500],
            details=details or {},
        )
    except Exception:
        # خطای audit نباید مسیر اصلی احراز هویت را از کار بیندازد.
        logger.exception("ثبت رویداد امنیتی ناموفق بود: %s", event_type)
