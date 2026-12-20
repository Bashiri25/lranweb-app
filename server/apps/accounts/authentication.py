from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.support.models import AccountSanction


class SanctionAwareJWTAuthentication(JWTAuthentication):
    """Reject all authenticated API access while an approved account sanction is effective."""

    def authenticate(self, request):
        authenticated = super().authenticate(request)
        if not authenticated:
            return None
        user, token = authenticated
        now = timezone.now()
        blocked = AccountSanction.objects.filter(
            target_user=user,
            status=AccountSanction.Status.ACTIVE,
            starts_at__lte=now,
        ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now)).exists()
        if blocked and request.path == "/api/v1/support/moderation/sanctions/appeals/":
            # A sanctioned user may access only their own sanction summary and appeal endpoint.
            return user, token
        if blocked:
            raise AuthenticationFailed(
                "دسترسی این حساب به‌دلیل محدودیت تأییدشده موقتاً غیرفعال است."
            )
        return user, token
