from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import User, UserRole

class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})
    roles = serializers.ListField(child=serializers.ChoiceField(choices=UserRole.choices), required=False)

    class Meta:
        model = User
        fields = ["username", "password", "email", "display_name", "phone_number", "roles"]

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def validate_phone_number(self, value):
        return value or None

    def create(self, validated_data):
        # رمز عبور باید با سازوکار امن Django هش شود.
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

class CurrentUserSerializer(serializers.ModelSerializer):
    roles = serializers.ListField(child=serializers.ChoiceField(choices=UserRole.choices), required=False)

    class Meta:
        model = User
        fields = ["public_id", "username", "email", "phone_number", "phone_verified",
                  "display_name", "roles", "is_profile_complete", "date_joined"]
        read_only_fields = ["public_id", "username", "phone_verified", "is_profile_complete", "date_joined"]

    def validate_phone_number(self, value):
        return value or None
