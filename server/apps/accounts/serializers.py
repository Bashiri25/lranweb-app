from django.db import transaction
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from .models import User, UserSession


class SanctionAwareTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Issue a session token; SanctionAwareJWTAuthentication restricts sanctioned sessions.

    Keeping token issuance available lets a sanctioned user reach the appeal endpoint,
    while the authentication class blocks every other protected API route.
    """
    def validate(self, attrs):
        data = super().validate(attrs)
        request = self.context.get("request")
        if request is not None and getattr(self, "user", None) is not None:
            from rest_framework_simplejwt.tokens import RefreshToken
            from .device_tracking import record_login_device, register_login_session
            device = record_login_device(request, self.user)
            refresh = RefreshToken(data["refresh"])
            data["refresh"] = register_login_session(self.user, refresh, device)
            data["access"] = str(RefreshToken(data["refresh"]).access_token)
        return data


from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
class SessionAwareTokenRefreshSerializer(TokenRefreshSerializer):
    """Only rotate refresh tokens for a currently active server-side login session."""

    def validate(self, attrs):
        with transaction.atomic():
            try:
                token = RefreshToken(attrs["refresh"])
            except (TokenError, ValueError, TypeError) as exc:
                raise InvalidToken("توکن تمدید معتبر نیست یا منقضی شده است.") from exc
            session_id = token.get("session_id")
            user_id = token.get("user_id")
            if not session_id or not user_id:
                raise AuthenticationFailed("این نشست قدیمی است؛ دوباره وارد حساب شوید.")
            session = UserSession.objects.select_for_update().filter(
                session_id=session_id, user_id=user_id, is_active=True
            ).first()
            user = User.objects.filter(pk=user_id).only("auth_token_version", "is_active").first()
            if session is None or user is None or not user.is_active:
                raise AuthenticationFailed("این نشست لغو شده یا دیگر معتبر نیست.")
            if token.get("session_version") != user.auth_token_version:
                raise AuthenticationFailed("نسخه امنیتی نشست تغییر کرده است؛ دوباره وارد شوید.")
            return super().validate(attrs)


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["username", "password", "email", "display_name", "phone_number"]

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def validate_phone_number(self, value):
        return value or None

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class CurrentUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["public_id", "username", "email", "phone_number", "phone_verified", "display_name", "headline", "bio", "skills", "profile_visibility", "city", "auto_join_city_groups", "allow_personalized_recommendations", "roles", "is_profile_complete", "date_joined"]
        read_only_fields = ["public_id", "username", "phone_number", "phone_verified", "roles", "is_profile_complete", "date_joined"]

    def validate_phone_number(self, value):
        return value or None
