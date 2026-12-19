from rest_framework import serializers
from .models import Workspace, Task, Milestone

class WorkspaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Workspace
        fields = ["public_id", "idea", "title", "created_at", "updated_at"]
        read_only_fields = ["public_id", "idea", "created_at", "updated_at"]

class TaskSerializer(serializers.ModelSerializer):
    assigned_name = serializers.SerializerMethodField()
    class Meta:
        model = Task
        fields = ["public_id", "workspace", "title", "description", "assigned_to", "assigned_name",
                  "created_by", "status", "priority", "due_at", "created_at", "updated_at"]
        read_only_fields = ["public_id", "created_by", "assigned_name", "created_at", "updated_at"]
    def get_assigned_name(self, obj):
        return (obj.assigned_to.display_name or obj.assigned_to.username) if obj.assigned_to else None

class MilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Milestone
        fields = ["public_id", "workspace", "title", "description", "target_date", "completed", "created_at"]
        read_only_fields = ["public_id", "created_at"]
