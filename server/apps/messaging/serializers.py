from rest_framework import serializers
from .models import Conversation, Participant, Message, CommunityGroup

class ParticipantSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.public_id", read_only=True)
    display_name = serializers.SerializerMethodField()
    class Meta:
        model = Participant
        fields = ["user_id", "display_name", "joined_at", "last_read_at"]
    def get_display_name(self, obj):
        return obj.user.display_name or obj.user.username

class MessageSerializer(serializers.ModelSerializer):
    sender_id = serializers.UUIDField(source="sender.public_id", read_only=True)
    sender_name = serializers.SerializerMethodField()
    class Meta:
        model = Message
        fields = ["public_id", "sender_id", "sender_name", "body", "created_at", "edited_at"]
        read_only_fields = ["public_id", "sender_name", "created_at", "edited_at"]
    def get_sender_name(self, obj):
        return obj.sender.display_name or obj.sender.username

class ConversationSerializer(serializers.ModelSerializer):
    participants = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    group = serializers.SerializerMethodField()
    class Meta:
        model = Conversation
        fields = ["public_id", "title", "conversation_type", "context_public_id", "participants", "last_message", "unread_count", "group", "created_at", "updated_at"]
    def get_participants(self, obj):
        active = obj.participants.filter(is_active=True).select_related("user")
        return ParticipantSerializer(active, many=True).data
    def get_last_message(self, obj):
        msg = obj.messages.filter(deleted_at__isnull=True).order_by("-created_at").first()
        return MessageSerializer(msg).data if msg else None
    def get_group(self, obj):
        try:
            group = obj.community_group
        except CommunityGroup.DoesNotExist:
            return None
        request = self.context.get("request")
        owner = group.created_by
        return {
            "owner_id": str(owner.public_id) if owner else None,
            "owner_name": (owner.display_name or owner.username) if owner else None,
            "is_owner": bool(request and request.user.is_authenticated and owner and owner.pk == request.user.pk),
            "join_policy": group.join_policy,
            "group_type": group.group_type,
            "description": group.description,
        }

    def get_unread_count(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return 0
        participant = obj.participants.filter(user=request.user, is_active=True).only("last_read_at").first()
        if not participant:
            return 0
        unread = obj.messages.filter(deleted_at__isnull=True).exclude(sender=request.user)
        if participant.last_read_at:
            unread = unread.filter(created_at__gt=participant.last_read_at)
        return unread.count()
