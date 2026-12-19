from rest_framework import serializers
from .models import Idea, IdeaBookmark, IdeaComment

class IdeaSerializer(serializers.ModelSerializer):
    owner_id = serializers.UUIDField(source="owner.public_id", read_only=True)
    owner_name = serializers.SerializerMethodField()
    bookmark_count = serializers.IntegerField(read_only=True)
    like_count = serializers.IntegerField(read_only=True)
    comment_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Idea
        fields = [
            "public_id", "owner_id", "owner_name", "title", "slug", "summary",
            "description", "problem", "solution", "target_audience", "industry",
            "tags", "status", "visibility", "stage", "seeking_team",
            "seeking_investment", "bookmark_count", "like_count", "comment_count", "created_at", "updated_at", "published_at"
        ]
        read_only_fields = ["public_id", "owner_id", "owner_name", "slug", "status", "created_at", "updated_at", "published_at", "bookmark_count"]

    def get_owner_name(self, obj):
        return obj.owner.display_name or obj.owner.username

    def validate_tags(self, value):
        if not isinstance(value, list) or len(value) > 20:
            raise serializers.ValidationError("حداکثر ۲۰ برچسب مجاز است.")
        if any(not isinstance(tag, str) or len(tag) > 40 for tag in value):
            raise serializers.ValidationError("هر برچسب باید متن و حداکثر ۴۰ نویسه باشد.")
        return value

class IdeaBookmarkSerializer(serializers.ModelSerializer):
    class Meta:
        model = IdeaBookmark
        fields = ["created_at"]
        read_only_fields = fields


class IdeaCommentSerializer(serializers.ModelSerializer):
    author_id = serializers.UUIDField(source="author.public_id", read_only=True)
    author_name = serializers.SerializerMethodField()
    parent_id = serializers.UUIDField(source="parent.public_id", read_only=True)

    class Meta:
        model = IdeaComment
        fields = ["public_id", "author_id", "author_name", "parent_id", "body", "created_at", "updated_at"]
        read_only_fields = ["public_id", "author_id", "author_name", "parent_id", "created_at", "updated_at"]

    def get_author_name(self, obj):
        return obj.author.display_name or obj.author.username

    def validate_body(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("متن دیدگاه نمی‌تواند خالی باشد.")
        return value
