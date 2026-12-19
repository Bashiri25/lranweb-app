from rest_framework import serializers
from .models import Conversation, Participant, Message

class ParticipantSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.public_id", read_only=True)
    display_name = serializers.SerializerMethodField()
    class Meta:
        model = Participant
        fields = ["user_id", "display_name", "joined_at", "last_read_at"]
    def get_display_name(self, obj):
        return obj.user.display_name or obj.user.username

class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()
    class Meta:
        model = Message
        fields = ["public_id", "sender_name", "body", "created_at", "edited_at"]
        read_only_fields = ["public_id", "sender_name", "created_at", "edited_at"]
    def get_sender_name(self, obj):
        return obj.sender.display_name or obj.sender.username

class ConversationSerializer(serializers.ModelSerializer):
    participants = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    class Meta:
        model = Conversation
        fields = ["public_id", "title", "conversation_type", "context_public_id", "participants", "last_message", "created_at", "updated_at"]

    def get_participants(self, obj):
        # فهرست اعضای فعلی را برگردان؛ اعضای حذف‌شده نباید از API افشا شوند.
        active_participants = obj.participants.filter(is_active=True).select_related("user")
        return ParticipantSerializer(active_participants, many=True).data

    def get_last_message(self, obj):
        msg = obj.messages.filter(deleted_at__isnull=True).order_by("-created_at").first()
        return MessageSerializer(msg).data if msg else None
