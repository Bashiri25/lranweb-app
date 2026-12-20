from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from .models import User, UserSession, PasswordLoginAttemptState, SecurityAuditEvent
from .audit import record_security_event


class SanctionAwareTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Issue a session token and apply persistent per-account password cooldowns."""

    def validate(self, attrs):
        request = self.context.get("request")
        raw_identifier = attrs.get(User.USERNAME_FIELD)
        candidate = None
        failure = None

        # Store only a keyed digest; never persist the submitted username or password.
        if isinstance(raw_identifier, str) and 1 <= len(raw_identifier) <= 150:
            candidate = User.objects.filter(
                **{f"{User.USERNAME_FIELD}__iexact": raw_identifier}
            ).first()

        if candidate is not None:
            identifier_digest = salted_hmac(
                "password-login-identifier",
                raw_identifier.casefold(),
                secret=settings.SECRET_KEY,
            ).hexdigest()
            with transaction.atomic():
                PasswordLoginAttemptState.objects.get_or_create(
                    identifier_digest=identifier_digest
                )
                state = PasswordLoginAttemptState.objects.select_for_update().get(
                    identifier_digest=identifier_digest
                )
                now = timezone.now()
                if state.locked_until and state.locked_until > now:
                    # Do not let an attacker permanently deny service to a victim by
                    # deliberately triggering the account cooldown. A correct password
                    # may still authenticate; incorrect guesses remain blocked.
                    raw_password = attrs.get("password")
                    if (
                        not isinstance(raw_password, str)
                        or not candidate.is_active
                        or not candidate.check_password(raw_password)
                    ):
                        raise AuthenticationFailed(
                            "نام کاربری یا رمز عبور معتبر نیست یا ورود موقتاً محدود شده است."
                        )
                if state.locked_until and state.locked_until <= now:
                    state.failed_attempts = 0
                    state.locked_until = None
                    state.save(update_fields=["failed_attempts", "locked_until", "updated_at"])

                try:
                    data = super().validate(attrs)
                except AuthenticationFailed as exc:
                    state.failed_attempts += 1
                    cooldown_minutes = None
                    if state.failed_attempts >= 5:
                        durations = (2, 5, 15, 30)
                        cooldown_minutes = durations[
                            min(state.consecutive_lockouts, len(durations) - 1)
                        ]
                        state.failed_attempts = 0
                        state.consecutive_lockouts += 1
                        state.locked_until = now + timedelta(minutes=cooldown_minutes)
                    state.save(update_fields=[
                        "failed_attempts", "consecutive_lockouts",
                        "locked_until", "updated_at",
                    ])
                    if request is not None:
                        record_security_event(
                            request,
                            SecurityAuditEvent.EventType.PASSWORD_LOGIN_FAILED,
                            user=candidate,
                            success=False,
                            details={
                                "failed_attempts": state.failed_attempts,
                                "cooldown_minutes": cooldown_minutes,
                            },
                        )
                    failure = exc
                else:
                    state.failed_attempts = 0
                    state.consecutive_lockouts = 0
                    state.locked_until = None
                    state.save(update_fields=[
                        "failed_attempts", "consecutive_lockouts",
                        "locked_until", "updated_at",
                    ])
            if failure is not None:
                raise failure
        else:
            data = super().validate(attrs)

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
