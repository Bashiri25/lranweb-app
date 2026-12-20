from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import User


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
        fields = ["public_id", "username", "email", "phone_number", "phone_verified", "display_name", "city", "auto_join_city_groups", "allow_personalized_recommendations", "roles", "is_profile_complete", "date_joined"]
        read_only_fields = ["public_id", "username", "phone_number", "phone_verified", "roles", "is_profile_complete", "date_joined"]

    def validate_phone_number(self, value):
        return value or None


import hashlib
import hmac
import logging
from django.conf import settings
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework.exceptions import AuthenticationFailed
from .audit import record_security_event
from .models import SecurityAuditEvent

logger = logging.getLogger(__name__)


class AuditedTokenObtainPairSerializer(TokenObtainPairSerializer):
    """ثبت نتیجه ورود بدون ذخیره نام کاربری خام یا رمز عبور."""

    def validate(self, attrs):
        request = self.context.get("request")
        try:
            data = super().validate(attrs)
        except AuthenticationFailed:
            if request is not None:
                supplied = str(attrs.get(self.username_field, "")).strip().lower()
                fingerprint = hmac.new(
                    settings.SECRET_KEY.encode(),
                    supplied.encode("utf-8", errors="ignore"),
                    hashlib.sha256,
                ).hexdigest()[:24]
                record_security_event(
                    request,
                    SecurityAuditEvent.EventType.LOGIN_FAILED,
                    success=False,
                    details={"identifier_fingerprint": fingerprint},
                )
            raise

        if request is not None:
            record_security_event(
                request,
                SecurityAuditEvent.EventType.PASSWORD_LOGIN,
                user=self.user,
            )
        return data
