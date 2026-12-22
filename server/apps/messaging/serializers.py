from rest_framework import serializers
from .models import Conversation, Participant, Message
from apps.teams.models import Team, TeamMembership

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
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "public_id", "title", "conversation_type", "context_public_id",
            "participants", "last_message", "unread_count", "created_at", "updated_at",
        ]

    def _current_participant(self, obj):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return None
        participant = obj.participants.filter(
            user=request.user, is_active=True
        ).first()
        if participant is None:
            return None
        if obj.conversation_type == Conversation.ConversationType.TEAM:
            team = Team.objects.filter(public_id=obj.context_public_id).first()
            if team is None:
                return None
            if team.owner_id != request.user.id and not TeamMembership.objects.filter(
                team=team, user=request.user
            ).exists():
                return None
        return participant

    def get_participants(self, obj):
        if self._current_participant(obj) is None:
            return []
        active = obj.participants.filter(is_active=True).select_related("user")
        return ParticipantSerializer(active, many=True).data

    def get_last_message(self, obj):
        participant = self._current_participant(obj)
        if participant is None:
            return None
        messages = obj.messages.filter(deleted_at__isnull=True)
        if not participant.can_view_history:
            messages = messages.filter(created_at__gte=participant.joined_at)
        message = messages.order_by("-created_at").first()
        return MessageSerializer(message).data if message else None

    def get_unread_count(self, obj):
        participant = self._current_participant(obj)
        request = self.context.get("request")
        if participant is None or request is None:
            return 0
        unread = obj.messages.filter(
            deleted_at__isnull=True,
            created_at__gte=participant.joined_at,
        ).exclude(sender=request.user)
        if participant.last_read_at:
            unread = unread.filter(created_at__gt=participant.last_read_at)
        return unread.count()
