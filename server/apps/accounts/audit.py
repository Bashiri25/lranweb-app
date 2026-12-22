import ipaddress
import logging

from django.conf import settings

from .models import SecurityAuditEvent

logger = logging.getLogger(__name__)

_SENSITIVE_DETAIL_KEYS = {
    "password", "token", "access_token", "refresh_token", "authorization",
    "otp", "code", "secret", "api_key", "client_secret",
    "refresh", "access", "jwt", "cookie", "session_token", "secret_key", "private_key",
}


def _parse_ip(value):
    try:
        return ipaddress.ip_address(str(value).strip())
    except (ValueError, TypeError):
        return None


def get_client_ip(request):
    """Resolve the client IP without trusting arbitrary X-Forwarded-For headers.

    Forwarded addresses are considered only when REMOTE_ADDR is an explicitly
    configured trusted proxy. The proxy chain is walked from right to left.
    """
    remote_ip = _parse_ip(request.META.get("REMOTE_ADDR", ""))
    if remote_ip is None:
        return None

    trusted_proxies = {
        parsed for parsed in (_parse_ip(value) for value in getattr(settings, "TRUSTED_PROXY_IPS", ()))
        if parsed is not None
    }
    if remote_ip not in trusted_proxies:
        return str(remote_ip)

    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if not forwarded:
        return str(remote_ip)

    forwarded_ips = [_parse_ip(value) for value in forwarded.split(",")]
    # Ignore the entire header if any hop is malformed.
    if not forwarded_ips or any(value is None for value in forwarded_ips):
        return str(remote_ip)

    for candidate in reversed(forwarded_ips):
        if candidate not in trusted_proxies:
            return str(candidate)
    return str(remote_ip)


def _safe_details(value):
    """Remove common credential fields recursively before persisting audit data."""
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            safe_key = str(key)[:80]
            if safe_key.lower() in _SENSITIVE_DETAIL_KEYS:
                continue
            cleaned[safe_key] = _safe_details(item)
        return cleaned
    if isinstance(value, (list, tuple)):
        return [_safe_details(item) for item in value[:100]]
    if isinstance(value, str):
        return value[:1000]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(value)[:500]


def record_security_event(request, event_type, *, user=None, success=True, details=None, raise_on_error=False):
    """ثبت حداقلی رویداد؛ رمز، OTP و JWT در این جدول ذخیره نمی‌شوند."""
    try:
        authenticated_user = getattr(request, "user", None)
        if user is None and authenticated_user is not None and authenticated_user.is_authenticated:
            user = authenticated_user

        SecurityAuditEvent.objects.create(
            user=user,
            event_type=event_type,
            success=success,
            ip_address=get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:500],
            details=_safe_details(details or {}),
        )
    except Exception:
        if raise_on_error:
            raise
        # خطای audit نباید مسیر اصلی احراز هویت را از کار بیندازد.
        logger.exception("ثبت رویداد امنیتی ناموفق بود: %s", event_type)
