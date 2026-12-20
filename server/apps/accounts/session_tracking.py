from datetime import datetime, timezone as datetime_timezone
from django.utils import timezone

from .models import AccountSession


def _request_metadata(request):
    if request is None:
        return None, ""
    # X-Forwarded-For عمداً استفاده نمی‌شود؛ مگر آنکه پراکسی مورد اعتماد تعریف شود.
    ip_address = request.META.get("REMOTE_ADDR")
    user_agent = request.META.get("HTTP_USER_AGENT", "")[:500]
    return ip_address, user_agent


def track_refresh_token(request, user, refresh_token, *, previous_jti=None):
    """ثبت/به‌روزرسانی metadata نشست با JTI؛ توکن خام ذخیره نمی‌شود."""
    try:
        from rest_framework_simplejwt.tokens import RefreshToken
        token = RefreshToken(refresh_token)
        jti = str(token["jti"])
        expires_at = datetime.fromtimestamp(int(token["exp"]), tz=datetime_timezone.utc)
        ip_address, user_agent = _request_metadata(request)
        defaults = {
            "user": user,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "expires_at": expires_at,
            "revoked_at": None,
        }
        if previous_jti and previous_jti != jti:
            updated = AccountSession.objects.filter(
                user=user, refresh_jti=previous_jti, revoked_at__isnull=True
            ).update(
                refresh_jti=jti,
                ip_address=ip_address,
                user_agent=user_agent,
                expires_at=expires_at,
                last_refreshed_at=timezone.now(),
                revoked_at=None,
            )
            if updated:
                return
        AccountSession.objects.update_or_create(
            refresh_jti=jti,
            defaults=defaults,
        )
    except Exception:
        # ثبت metadata نباید ورود یا تمدید توکن را از کار بیندازد.
        import logging
        logging.getLogger(__name__).exception("Account session metadata could not be recorded")
