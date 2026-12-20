import uuid
from django.conf import settings
from django.db import models
from .storage import PrivateMessageAttachmentStorage

class Conversation(models.Model):
    class ConversationType(models.TextChoices):
        PRIVATE = "private", "خصوصی"
        GROUP = "group", "گروهی"
        IDEA = "idea", "ایده"
        INVESTMENT = "investment", "سرمایه‌گذاری"
        TEAM = "team", "تیم"
        SERVICE = "service", "خدمات"

    conversation_type = models.CharField(max_length=16, choices=ConversationType.choices, default=ConversationType.PRIVATE)
    context_public_id = models.UUIDField(null=True, blank=True)
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    title = models.CharField(max_length=160, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_conversations")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class Participant(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="private_conversations")
    joined_at = models.DateTimeField(auto_now_add=True)
    last_read_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["conversation", "user"], name="unique_conversation_participant")]

class Message(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="private_messages")
    body = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    edited_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    class Meta: ordering = ["created_at"]


class CommunityGroup(models.Model):
    """گروه عمومی شهری یا موضوعی؛ مدیریت و ساخت گروه از پنل مدیر انجام می‌شود."""
    class GroupType(models.TextChoices):
        CITY = "city", "شهری"
        PROFESSIONAL = "professional", "تخصصی"
        CAREER = "career", "شغلی"
        ENTREPRENEURSHIP = "entrepreneurship", "کارآفرینی"
        EDUCATION = "education", "آموزشی"
        TOPIC = "topic", "موضوعی"

    conversation = models.OneToOneField(Conversation, on_delete=models.CASCADE, related_name="community_group")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="created_community_groups")
    description = models.TextField(blank=True, default="")
    group_type = models.CharField(max_length=24, choices=GroupType.choices, default=GroupType.CITY)
    city = models.CharField(max_length=100, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "گروه شهری"
        verbose_name_plural = "گروه‌های شهری"

    def __str__(self):
        return self.conversation.title or self.get_group_type_display()


class MessageAttachment(models.Model):
    class ScanStatus(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی امنیتی"
        CLEAN = "clean", "تأییدشده"
        REJECTED = "rejected", "ردشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="attachments")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="message_attachments",
    )
    file = models.FileField(
        upload_to="message-attachments/%Y/%m/",
        storage=PrivateMessageAttachmentStorage(),
    )
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=120, default="application/octet-stream")
    size = models.PositiveBigIntegerField()
    scan_status = models.CharField(
        max_length=12, choices=ScanStatus.choices, default=ScanStatus.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["message", "scan_status", "deleted_at"], name="msg_attach_scan_idx"),
        ]

    def __str__(self):
        return self.original_name
