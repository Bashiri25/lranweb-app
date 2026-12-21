from rest_framework import serializers

from .models import ExpertProfile, ServiceListing, ServiceRequest


class ExpertProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.public_id", read_only=True)
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = ExpertProfile
        fields = [
            "public_id", "user_id", "display_name", "headline", "bio", "skills",
            "experience_years", "city", "remote_available", "is_available",
            "verified", "updated_at",
        ]
        read_only_fields = [
            "public_id", "user_id", "display_name", "verified", "updated_at",
        ]

    def get_display_name(self, obj):
        return obj.user.display_name or obj.user.username


class ServiceListingSerializer(serializers.ModelSerializer):
    provider_name = serializers.SerializerMethodField()

    class Meta:
        model = ServiceListing
        fields = [
            "public_id", "provider_name", "title", "description", "category",
            "skills", "pricing_type", "price_amount", "currency", "status",
            "created_at",
        ]
        read_only_fields = [
            "public_id", "provider_name", "status", "created_at",
        ]

    def get_provider_name(self, obj):
        return obj.provider.display_name or obj.provider.username


class ServiceRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceRequest
        fields = [
            "public_id", "listing", "customer", "message", "budget_amount",
            "status", "created_at",
        ]
        read_only_fields = [
            "public_id", "customer", "status", "created_at",
        ]


class ExpertDirectoryQuerySerializer(serializers.Serializer):
    skill = serializers.CharField(
        required=False, allow_blank=True, max_length=80, trim_whitespace=True
    )
    city = serializers.CharField(
        required=False, allow_blank=True, max_length=100, trim_whitespace=True
    )
    q = serializers.CharField(
        required=False, allow_blank=True, max_length=120, trim_whitespace=True
    )
