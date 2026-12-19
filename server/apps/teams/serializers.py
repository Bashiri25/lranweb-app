from rest_framework import serializers
from .models import Team, TeamInvitation, TeamMembership

class TeamSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.display_name", read_only=True)
    member_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Team
        fields = ["public_id", "idea", "owner_name", "title", "description", "collaboration_type",
                  "is_open", "member_count", "created_at"]
        read_only_fields = ["public_id", "owner_name", "member_count", "created_at", "idea"]

class InvitationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamInvitation
        fields = ["invited_user", "message"]

class InvitationSerializer(serializers.ModelSerializer):
    team_title = serializers.CharField(source="team.title", read_only=True)
    class Meta:
        model = TeamInvitation
        fields = ["public_id", "team", "team_title", "invited_user", "invited_by", "message",
                  "status", "created_at", "responded_at"]
        read_only_fields = fields
