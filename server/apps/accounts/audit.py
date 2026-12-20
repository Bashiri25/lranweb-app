import logging

from django.db import transaction

from .models import SecurityAuditEvent

logger = logging.getLogger(__name__)

def record_security_event(request, event_type, *, user=None, success=True, details=None):
    """ثبت حداقلی رویداد؛ رمز، OTP و JWT در این جدول ذخیره نمی‌شوند."""
    # X-Forwarded-For is client-controlled unless a trusted proxy sanitizes it.
    # Keep the socket peer address here; trusted-proxy parsing belongs in deployment config.
    ip = request.META.get("REMOTE_ADDR")
    try:
        # A savepoint prevents a failed audit insert from poisoning an outer
        # business transaction when the caller intentionally treats audit as best-effort.
        with transaction.atomic():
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
