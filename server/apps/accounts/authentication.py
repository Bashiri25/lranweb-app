from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import UserSession


class SessionBoundJWTAuthentication(JWTAuthentication):
    """
    Reject access tokens unless their server-side session is still active.
    This makes logout and per-device revocation effective immediately.
    """

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None

        user, validated_token = result
        session_id = validated_token.get("sid")
        if not session_id:
            raise AuthenticationFailed("نشست این توکن معتبر نیست.")

        now = timezone.now()
        session = UserSession.objects.filter(
            id=session_id,
            user=user,
            revoked_at__isnull=True,
            expires_at__gt=now,
        ).first()
        if session is None:
            raise AuthenticationFailed("این نشست پایان یافته یا لغو شده است.")

        # Avoid a database write on every API request.
        if session.last_seen_at is None or (now - session.last_seen_at).total_seconds() >= 300:
            UserSession.objects.filter(
                id=session.id, revoked_at__isnull=True
            ).update(last_seen_at=now)

        return user, validated_token
