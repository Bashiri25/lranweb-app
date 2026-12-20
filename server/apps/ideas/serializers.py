from rest_framework import serializers
from .models import Idea, IdeaBookmark


class IdeaSerializer(serializers.ModelSerializer):
    owner_id = serializers.UUIDField(source="owner.public_id", read_only=True)
    owner_name = serializers.SerializerMethodField()
    bookmark_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Idea
        fields = [
            "public_id", "owner_id", "owner_name", "title", "slug", "summary",
            "description", "problem", "solution", "target_audience", "industry",
            "tags", "status", "visibility", "stage", "seeking_team",
            "seeking_investment", "bookmark_count", "created_at", "updated_at", "published_at"
        ]
        read_only_fields = ["public_id", "owner_id", "owner_name", "slug", "status", "created_at", "updated_at", "published_at", "bookmark_count"]

    def get_owner_name(self, obj):
        return obj.owner.display_name or obj.owner.username

    def validate_tags(self, value):
        if not isinstance(value, list) or len(value) > 20:
            raise serializers.ValidationError("حداکثر ۲۰ برچسب مجاز است.")

        normalized = []
        seen = set()
        for tag in value:
            if not isinstance(tag, str):
                raise serializers.ValidationError("هر برچسب باید متن باشد.")

            tag = tag.strip()
            if not tag:
                raise serializers.ValidationError("برچسب خالی مجاز نیست.")
            if len(tag) > 40:
                raise serializers.ValidationError("هر برچسب باید حداکثر ۴۰ نویسه باشد.")

            normalized_key = tag.casefold()
            if normalized_key not in seen:
                normalized.append(tag)
                seen.add(normalized_key)

        return normalized


class IdeaBookmarkSerializer(serializers.ModelSerializer):
    class Meta:
        model = IdeaBookmark
        fields = ["created_at"]
        read_only_fields = fields
