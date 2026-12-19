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


class MessageAttachmentUploadSerializer(serializers.Serializer):
    file = serializers.FileField(write_only=True)

    MAX_FILE_SIZE = 25 * 1024 * 1024
    ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt", ".csv"}

    def validate_file(self, uploaded_file):
        from pathlib import Path
        suffix = Path(uploaded_file.name).suffix.lower()
        if suffix not in self.ALLOWED_EXTENSIONS:
            raise serializers.ValidationError("نوع فایل پیوست مجاز نیست.")
        if uploaded_file.size > self.MAX_FILE_SIZE:
            raise serializers.ValidationError("حجم پیوست نباید بیشتر از ۲۵ مگابایت باشد.")

        header = uploaded_file.read(16)
        uploaded_file.seek(0)
        valid = False
        if suffix == ".pdf":
            valid = header.startswith(b"%PDF-")
        elif suffix == ".png":
            valid = header.startswith(bytes.fromhex("89504e470d0a1a0a"))
        elif suffix in {".jpg", ".jpeg"}:
            valid = header.startswith(bytes.fromhex("ffd8ff"))
        elif suffix == ".webp":
            valid = header.startswith(b"RIFF") and header[8:12] == b"WEBP"
        elif suffix in {".txt", ".csv"}:
            sample = uploaded_file.read(4096)
            uploaded_file.seek(0)
            try:
                sample.decode("utf-8-sig")
                valid = bytes([0]) not in sample
            except UnicodeDecodeError:
                valid = False
        if not valid:
            raise serializers.ValidationError("محتوای فایل با پسوند اعلام‌شده مطابقت ندارد.")
        return uploaded_file


class MessageAttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        from .models import MessageAttachment
        model = MessageAttachment
        fields = ["public_id", "original_name", "content_type", "size", "scan_status", "created_at"]
        read_only_fields = fields
