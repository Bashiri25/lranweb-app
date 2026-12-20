from rest_framework import serializers

from .models import Extension


class ExtensionPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Extension
        fields = ("public_id", "slug", "name", "version", "description", "publisher", "manifest")


class ExtensionAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Extension
        fields = ("public_id", "slug", "name", "version", "description", "publisher",
                  "manifest", "settings_schema", "settings", "status")
        read_only_fields = ("public_id",)
