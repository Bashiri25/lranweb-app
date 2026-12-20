from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from .models import CalendarEvent, EventParticipant, EventResource

User = get_user_model()


class CalendarEventSerializer(serializers.ModelSerializer):
    organizer_id = serializers.UUIDField(source="organizer.public_id", read_only=True)
    organizer_name = serializers.SerializerMethodField()
    participant_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = CalendarEvent
        fields = (
            "public_id", "organizer_id", "organizer_name", "title", "description",
            "event_type", "visibility", "status", "starts_at", "ends_at",
            "timezone_name", "location", "meeting_url", "capacity",
            "participant_count", "created_at", "updated_at",
        )
        read_only_fields = ("public_id", "organizer_id", "organizer_name", "status", "created_at", "updated_at")

    def get_organizer_name(self, obj):
        return obj.organizer.display_name or obj.organizer.username

    def validate(self, attrs):
        starts_at = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        ends_at = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        if starts_at and ends_at and ends_at <= starts_at:
            raise serializers.ValidationError({"ends_at": "زمان پایان باید بعد از زمان شروع باشد."})
        if starts_at and starts_at <= timezone.now() and (
            self.instance is None or starts_at != self.instance.starts_at
        ):
            raise serializers.ValidationError({"starts_at": "زمان شروع رویداد باید در آینده باشد."})
        capacity = attrs.get("capacity", getattr(self.instance, "capacity", None))
        if capacity is not None and capacity < 1:
            raise serializers.ValidationError({"capacity": "ظرفیت باید حداقل یک نفر باشد."})
        timezone_name = attrs.get("timezone_name", getattr(self.instance, "timezone_name", "Asia/Tehran"))
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo(timezone_name)
        except (KeyError, TypeError, ValueError):
            raise serializers.ValidationError({"timezone_name": "منطقه زمانی معتبر نیست."})
        return attrs


class EventInviteSerializer(serializers.Serializer):
    user_public_id = serializers.UUIDField()

    def validate_user_public_id(self, value):
        try:
            user = User.objects.get(public_id=value, is_active=True)
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربر فعال پیدا نشد.")
        self.context["invitee"] = user
        return value


class EventResponseSerializer(serializers.Serializer):
    response = serializers.ChoiceField(choices=("accepted", "declined"))


class EventParticipantSerializer(serializers.ModelSerializer):
    user_public_id = serializers.UUIDField(source="user.public_id", read_only=True)
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = EventParticipant
        fields = ("user_public_id", "display_name", "role", "response", "invited_at", "responded_at")
        read_only_fields = fields

    def get_display_name(self, obj):
        return obj.user.display_name or obj.user.username



class MeetingDecisionInputSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    details = serializers.CharField(max_length=3000, required=False, allow_blank=True, default="")


class MeetingActionItemInputSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(max_length=3000, required=False, allow_blank=True, default="")
    assignee_public_id = serializers.UUIDField()
    due_at = serializers.DateTimeField(required=False, allow_null=True)


class MeetingMinutesInputSerializer(serializers.Serializer):
    summary = serializers.CharField(max_length=10000, required=False, allow_blank=True, default="")
    decisions = MeetingDecisionInputSerializer(many=True, required=False, default=list)
    action_items = MeetingActionItemInputSerializer(many=True, required=False, default=list)



class EventResourceSerializer(serializers.ModelSerializer):
    public_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = EventResource
        fields = (
            "public_id", "name", "resource_type", "description",
            "location", "capacity", "is_active", "created_at",
        )
        read_only_fields = ("public_id", "is_active", "created_at")

    def validate_capacity(self, value):
        if value is not None and value < 1:
            raise serializers.ValidationError("ظرفیت باید حداقل یک نفر باشد.")
        return value


class ResourceReservationInputSerializer(serializers.Serializer):
    resource_public_id = serializers.UUIDField()



class MeetingActionItemStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=("open", "in_progress", "completed", "cancelled"))
