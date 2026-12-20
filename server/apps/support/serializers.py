from rest_framework import serializers
from .models import SupportTicket, SupportTicketMessage


class SupportTicketMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()

    class Meta:
        model = SupportTicketMessage
        fields = ["public_id", "sender_name", "body", "is_internal", "created_at"]
        read_only_fields = ["public_id", "sender_name", "is_internal", "created_at"]

    def get_sender_name(self, obj):
        return obj.sender.display_name or obj.sender.username


class SupportTicketSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    assigned_manager_name = serializers.SerializerMethodField()
    messages = serializers.SerializerMethodField()

    class Meta:
        model = SupportTicket
        fields = ["public_id", "kind", "subject", "description", "priority", "status", "user_name", "assigned_manager", "assigned_manager_name", "messages", "last_message_at", "resolved_at", "closed_at", "created_at", "updated_at"]
        read_only_fields = ["public_id", "priority", "status", "user_name", "assigned_manager", "assigned_manager_name", "messages", "last_message_at", "resolved_at", "closed_at", "created_at", "updated_at"]

    def get_user_name(self, obj):
        return obj.user.display_name or obj.user.username

    def get_assigned_manager_name(self, obj):
        if not obj.assigned_manager_id:
            return None
        user = obj.assigned_manager.user
        return user.display_name or user.username

    def get_messages(self, obj):
        request = self.context.get("request")
        rows = obj.messages.select_related("sender").all()
        if not (request and request.user.is_authenticated and self.context.get("is_manager")):
            rows = rows.filter(is_internal=False)
        return SupportTicketMessageSerializer(rows, many=True).data

    def validate_subject(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("عنوان درخواست الزامی است.")
        return value

    def validate_description(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("شرح درخواست الزامی است.")
        return value
