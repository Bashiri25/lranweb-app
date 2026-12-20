from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.support.models import AccountSanction
from .models import UserDevice, UserSession


class SanctionAwareJWTAuthentication(JWTAuthentication):
    """Reject all authenticated API access while an approved account sanction is effective."""

    def authenticate(self, request):
        authenticated = super().authenticate(request)
        if not authenticated:
            return None
        user, token = authenticated
        if token.get("session_version", 1) != user.auth_token_version:
            raise AuthenticationFailed("نشست شما پس از تغییر تنظیمات امنیتی حساب باطل شده است؛ دوباره وارد شوید.")
        session_id = token.get("session_id")
        if session_id and not UserSession.objects.filter(
            user=user, session_id=session_id, is_active=True
        ).exists():
            raise AuthenticationFailed("این نشست لغو شده است؛ دوباره وارد حساب شوید.")
        device_id = token.get("device_id")
        if device_id and not UserDevice.objects.filter(
            user=user, device_id=device_id, is_active=True
        ).exists():
            raise AuthenticationFailed("این دستگاه غیرفعال شده است؛ دوباره وارد حساب شوید.")
        now = timezone.now()
        blocked = AccountSanction.objects.filter(
            target_user=user,
            status=AccountSanction.Status.ACTIVE,
            starts_at__lte=now,
        ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now)).exists()
        if blocked:
            # Keep only the minimum self-service routes available to sanctioned users:
            # their sanction details/appeal center and their own notification inbox.
            if request.path == "/api/v1/support/moderation/sanctions/appeals/":
                return user, token
            if request.method == "GET" and request.path in (
                "/api/v1/notifications/",
                "/api/v1/notifications/unread-count/",
            ):
                return user, token
            if request.method == "POST" and (
                request.path == "/api/v1/notifications/read-all/"
                or (
                    request.path.startswith("/api/v1/notifications/")
                    and request.path.endswith("/read/")
                )
            ):
                return user, token
        if blocked:
            raise AuthenticationFailed(
                "دسترسی این حساب به‌دلیل محدودیت تأییدشده موقتاً غیرفعال است."
            )
        return user, token
