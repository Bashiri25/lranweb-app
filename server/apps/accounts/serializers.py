from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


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
            from .device_tracking import record_login_device
            device = record_login_device(request, self.user)
            refresh = RefreshToken(data["refresh"])
            refresh["session_version"] = self.user.auth_token_version
            if device:
                refresh["device_id"] = str(device.device_id)
            data["refresh"] = str(refresh)
            data["access"] = str(refresh.access_token)
        return data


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
        fields = ["public_id", "username", "email", "phone_number", "phone_verified", "display_name", "headline", "bio", "skills", "profile_visibility", "city", "auto_join_city_groups", "allow_personalized_recommendations", "roles", "is_profile_complete", "date_joined"]
        read_only_fields = ["public_id", "username", "phone_number", "phone_verified", "roles", "is_profile_complete", "date_joined"]

    def validate_phone_number(self, value):
        return value or None
