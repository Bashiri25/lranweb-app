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
    report_evidence = serializers.SerializerMethodField()
    moderation_history = serializers.SerializerMethodField()
    moderation_result = serializers.SerializerMethodField()

    class Meta:
        model = SupportTicket
        fields = ["public_id", "kind", "subject", "description", "priority", "status", "user_name", "assigned_manager", "assigned_manager_name", "messages", "report_evidence", "moderation_history", "moderation_result", "last_message_at", "resolved_at", "closed_at", "created_at", "updated_at"]
        read_only_fields = ["public_id", "priority", "status", "user_name", "assigned_manager", "assigned_manager_name", "messages", "last_message_at", "resolved_at", "closed_at", "created_at", "updated_at"]

    def get_report_evidence(self, obj):
        if not self.context.get("is_manager") or obj.kind != SupportTicket.Kind.REPORT:
            return None
        return {
            "conversation_id": str(obj.reported_conversation.public_id) if obj.reported_conversation_id else None,
            "message_id": str(obj.reported_message.public_id) if obj.reported_message_id else None,
            "reported_user_id": str(obj.reported_user.public_id) if obj.reported_user_id else None,
            "category": obj.report_category,
            "message_snapshot": {
                "body": obj.reported_message_body_snapshot,
                "sender_name": obj.reported_message_sender_snapshot,
                "created_at": obj.reported_message_created_at_snapshot,
            } if obj.reported_message_body_snapshot else None,
            "decision": obj.decision,
            "decision_note": obj.decision_note,
            "decided_at": obj.decided_at,
        }

    def get_moderation_result(self, obj):
        request = self.context.get("request")
        if (
            obj.kind != SupportTicket.Kind.REPORT
            or not request or not request.user.is_authenticated
            or request.user.pk != obj.user_id or not obj.decision
        ):
            return None
        return {
            "decision": obj.decision,
            "note": obj.decision_note,
            "decided_at": obj.decided_at,
        }

    def get_moderation_history(self, obj):
        if not self.context.get("is_manager") or obj.kind != SupportTicket.Kind.REPORT:
            return None
        return [{
            "actor_name": row.actor.display_name or row.actor.username,
            "action": row.action,
            "metadata": row.metadata,
            "created_at": row.created_at,
        } for row in obj.moderation_audit_logs.select_related("actor").all()[:100]]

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

    def validate_kind(self, value):
        if value == SupportTicket.Kind.REPORT:
            raise serializers.ValidationError(
                "برای گزارش تخلف از مسیر اختصاصی گزارش گفتگو استفاده کن تا مستندات به پرونده متصل شوند."
            )
        return value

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
