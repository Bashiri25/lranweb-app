from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import UserSession
from .audit import get_client_ip


def _refresh_lifetime():
    return settings.SIMPLE_JWT.get("REFRESH_TOKEN_LIFETIME", timedelta(days=1))


@transaction.atomic
def create_session_tokens(user, request=None):
    """Issue a refresh/access pair bound to one persistent server-side session."""
    now = timezone.now()
    session = UserSession.objects.create(
        user=user,
        expires_at=now + _refresh_lifetime(),
        ip_address=get_client_ip(request) if request else None,
        user_agent=(request.META.get("HTTP_USER_AGENT", "")[:512] if request else ""),
    )
    refresh = RefreshToken.for_user(user)
    session.refresh_jti = str(refresh["jti"])
    session.save(update_fields=["refresh_jti"])
    refresh["sid"] = str(session.id)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "session_id": str(session.id),
    }


class SessionTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        refresh = super().get_token(user)
        session = UserSession.objects.create(
            user=user,
            expires_at=timezone.now() + _refresh_lifetime(),
        )
        session.refresh_jti = str(refresh["jti"])
        session.save(update_fields=["refresh_jti"])
        refresh["sid"] = str(session.id)
        return refresh

    @transaction.atomic
    def validate(self, attrs):
        data = super().validate(attrs)
        refresh = RefreshToken(data["refresh"])
        session = UserSession.objects.get(id=refresh["sid"])
        request = self.context.get("request")
        if request is not None:
            session.ip_address = get_client_ip(request)
            session.user_agent = request.META.get("HTTP_USER_AGENT", "")[:512]
            session.save(update_fields=["ip_address", "user_agent"])
        data["session_id"] = str(session.id)
        return data


class SessionTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        try:
            refresh = RefreshToken(attrs["refresh"])
            session_id = refresh.get("sid")
            user_id = refresh.get("user_id")
        except Exception as exc:
            raise InvalidToken("توکن تمدید معتبر نیست.") from exc

        with transaction.atomic():
            session = UserSession.objects.select_for_update().filter(
                id=session_id,
                user_id=user_id,
                revoked_at__isnull=True,
                expires_at__gt=timezone.now(),
            ).first()
            if session is None:
                raise InvalidToken("این نشست پایان یافته یا لغو شده است.")
            if not session.refresh_jti or str(session.refresh_jti) != str(refresh.get("jti")):
                raise InvalidToken("توکن تمدید دیگر متعلق به این نشست نیست.")

            data = super().validate(attrs)
            rotated_refresh = data.get("refresh")
            if rotated_refresh:
                new_token = RefreshToken(rotated_refresh)
                UserSession.objects.filter(
                    id=session.id, revoked_at__isnull=True
                ).update(refresh_jti=str(new_token["jti"]))
            return data


class SessionTokenObtainPairView(TokenObtainPairView):
    serializer_class = SessionTokenObtainPairSerializer


class SessionTokenRefreshView(TokenRefreshView):
    serializer_class = SessionTokenRefreshSerializer
