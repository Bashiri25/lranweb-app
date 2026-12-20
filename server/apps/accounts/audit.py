import logging

from .models import SecurityAuditEvent
from rest_framework.settings import api_settings

logger = logging.getLogger(__name__)

def record_security_event(request, event_type, *, user=None, success=True, details=None):
    """ثبت حداقلی رویداد؛ رمز، OTP و JWT در این جدول ذخیره نمی‌شوند."""
    # Trust forwarded addresses only when the deployment explicitly configures
    # the exact number of trusted reverse proxies (same contract as DRF throttling).
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    proxy_count = api_settings.NUM_PROXIES
    if forwarded and proxy_count:
        addresses = [item.strip() for item in forwarded.split(",") if item.strip()]
        ip = addresses[-proxy_count] if len(addresses) >= proxy_count else request.META.get("REMOTE_ADDR")
    else:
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
