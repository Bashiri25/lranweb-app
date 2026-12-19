from rest_framework import serializers
from .models import Notification

class NotificationSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()
    class Meta:
        model = Notification
        fields = ["public_id", "actor_name", "notification_type", "title", "body",
                  "target_type", "target_id", "is_read", "created_at", "read_at"]
        read_only_fields = fields
    def get_actor_name(self, obj):
        return (obj.actor.display_name or obj.actor.username) if obj.actor else None
