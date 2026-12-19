from rest_framework import serializers
from .models import User, UserRole

class CurrentUserSerializer(serializers.ModelSerializer):
    roles = serializers.ListField(child=serializers.ChoiceField(choices=UserRole.choices), required=False)

    class Meta:
        model = User
        fields = ["public_id", "username", "email", "phone_number", "phone_verified",
                  "display_name", "roles", "is_profile_complete", "date_joined"]
        read_only_fields = ["public_id", "username", "phone_verified", "is_profile_complete", "date_joined"]

    def validate_phone_number(self, value):
        return value or None
