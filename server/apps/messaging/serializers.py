from rest_framework import serializers
from .models import Conversation, Participant, Message

class ParticipantSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.public_id", read_only=True)
    display_name = serializers.SerializerMethodField()
    class Meta:
        model = Participant
        fields = ["user_id", "display_name", "role", "joined_at", "last_read_at"]
    def get_display_name(self, obj):
        return obj.user.display_name or obj.user.username

class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()
    reactions = serializers.SerializerMethodField()
    reply_to_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    reply_to_public_id = serializers.UUIDField(source="reply_to.public_id", read_only=True)
    reply_to_preview = serializers.SerializerMethodField()
    attachments = serializers.SerializerMethodField()
    class Meta:
        model = Message
        fields = ["public_id", "sender_name", "body", "created_at", "edited_at", "reactions", "reply_to_id", "reply_to_public_id", "reply_to_preview", "attachments"]
        read_only_fields = ["public_id", "sender_name", "created_at", "edited_at", "reply_to_public_id", "reply_to_preview"]
    def get_sender_name(self, obj):
        return obj.sender.display_name or obj.sender.username

    def get_reply_to_preview(self, obj):
        original = obj.reply_to
        if not original:
            return None
        return {
            "public_id": str(original.public_id),
            "sender_name": original.sender.display_name or original.sender.username,
            "body": None if original.deleted_at else original.body[:180],
            "deleted": original.deleted_at is not None,
        }

    def get_attachments(self, obj):
        attachments = [item for item in obj.attachments.all() if item.document.is_active]
        return [
            {
                "document_id": str(item.document.public_id),
                "title": item.document.title,
                "file_name": item.document.file.name.rsplit("/", 1)[-1] if item.document.file else None,
                "download_path": (
                    f"/api/v1/messaging/messages/{obj.public_id}/"
                    f"attachments/{item.document.public_id}/download/"
                ),
                "created_at": item.created_at,
            }
            for item in attachments
        ]

    def get_reactions(self, obj):
        request = self.context.get("request")
        counts = {}
        mine = set()
        for reaction in obj.reactions.all():
            counts[reaction.emoji] = counts.get(reaction.emoji, 0) + 1
            if request and request.user.is_authenticated and reaction.user_id == request.user.pk:
                mine.add(reaction.emoji)
        return [
            {"emoji": emoji, "count": count, "reacted_by_me": emoji in mine}
            for emoji, count in sorted(counts.items())
        ]

class ConversationSerializer(serializers.ModelSerializer):
    participants = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    class Meta:
        model = Conversation
        fields = ["public_id", "title", "conversation_type", "context_public_id", "participants", "last_message", "unread_count", "created_at", "updated_at"]
    def get_participants(self, obj):
        # اعضای خارج‌شده یا غیرفعال نباید در خروجی گفت‌وگو نمایش داده شوند.
        active_participants = obj.participants.filter(is_active=True).select_related("user")
        return ParticipantSerializer(active_participants, many=True).data

    def get_last_message(self, obj):
        # فهرست گفتگوها آخرین پیام را prefetch می‌کند تا برای هر ردیف query جدا اجرا نشود.
        latest_messages = getattr(obj, "latest_messages", None)
        if latest_messages is not None:
            msg = latest_messages[0] if latest_messages else None
        else:
            msg = obj.messages.filter(
                deleted_at__isnull=True
            ).order_by("-created_at", "-pk").first()
        return MessageSerializer(msg, context=self.context).data if msg else None

    def get_unread_count(self, obj):
        # فهرست گفتگوها این مقدار را annotate می‌کند؛ برای پاسخ‌های تکی fallback داریم.
        if hasattr(obj, "unread_count"):
            return obj.unread_count
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return 0
        participant = obj.participants.filter(
            user=request.user, is_active=True
        ).only("last_read_at").first()
        if not participant:
            return 0
        messages = obj.messages.filter(
            deleted_at__isnull=True
        ).exclude(sender=request.user)
        if participant.last_read_at:
            messages = messages.filter(created_at__gt=participant.last_read_at)
        return messages.count()


class CommunityGroupMemberSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.public_id", read_only=True)
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = Participant
        fields = ["user_id", "display_name", "role", "joined_at"]

    def get_display_name(self, obj):
        return obj.user.display_name or obj.user.username
