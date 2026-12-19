import uuid
from django.conf import settings
from django.db import models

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
    class Role(models.TextChoices):
        MEMBER = "member", "عضو"
        MODERATOR = "moderator", "ناظر"
        ADMIN = "admin", "مدیر"

    role = models.CharField(max_length=12, choices=Role.choices, default=Role.MEMBER)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="private_conversations")
    joined_at = models.DateTimeField(auto_now_add=True)
    last_read_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_muted = models.BooleanField(default=False)
    muted_until = models.DateTimeField(null=True, blank=True)
    last_active_at = models.DateTimeField(null=True, blank=True)
    typing_until = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["conversation", "user"], name="unique_conversation_participant")]

class Message(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="private_messages")
    reply_to = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replies",
    )
    body = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    edited_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["sender", "created_at"], name="msg_sender_created_idx")]






class MessageAttachment(models.Model):
    """اتصال یک سند امن به پیام؛ فایل در ذخیره‌ساز خصوصی اسناد باقی می‌ماند."""
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="attachments")
    document = models.ForeignKey(
        "documents.SecureDocument",
        on_delete=models.PROTECT,
        related_name="message_attachments",
    )
    attached_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="message_attachments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["message", "document"],
                name="unique_message_document_attachment",
            ),
        ]




class MessagePin(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="pin_record")
    pinned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pinned_messages",
    )
    pinned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pinned_at"]
        constraints = [
            models.UniqueConstraint(fields=["message"], name="unique_message_pin"),
        ]


class MessageReaction(models.Model):
    class Emoji(models.TextChoices):
        LIKE = "👍", "پسندیدن"
        LOVE = "❤️", "علاقه"
        LAUGH = "😂", "خنده"
        WOW = "😮", "تعجب"
        SAD = "😢", "ناراحتی"
        CELEBRATE = "🎉", "تبریک"
        FIRE = "🔥", "عالی"
        CLAP = "👏", "تشویق"
        IDEA = "💡", "ایده"
        PRAY = "🙏", "قدردانی"

    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="message_reactions",
    )
    emoji = models.CharField(max_length=16, choices=Emoji.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["message", "user", "emoji"],
                name="unique_message_user_emoji",
            ),
        ]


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
    is_private = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "گروه شهری"
        verbose_name_plural = "گروه‌های شهری"

    def __str__(self):
        return self.conversation.title or self.get_group_type_display()




class CommunityGroupInvite(models.Model):
    """دعوت محرمانه گروه؛ توکن خام ذخیره نمی‌شود و فقط هش آن نگهداری می‌شود."""
    group = models.ForeignKey(CommunityGroup, on_delete=models.CASCADE, related_name="invites")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_community_group_invites",
    )
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    max_uses = models.PositiveSmallIntegerField(default=1)
    use_count = models.PositiveSmallIntegerField(default=0)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["group", "expires_at"], name="group_invite_expiry_idx"),
        ]

class MessageReport(models.Model):
    class Reason(models.TextChoices):
        SPAM = "spam", "هرزنامه"
        HARASSMENT = "harassment", "آزار و تهدید"
        SCAM = "scam", "کلاهبرداری"
        INAPPROPRIATE = "inappropriate", "محتوای نامناسب"
        OTHER = "other", "سایر"
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        REVIEWED = "reviewed", "بررسی‌شده"
        DISMISSED = "dismissed", "ردشده"
        ACTIONED = "actioned", "اقدام انجام شد"
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="reports")
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="message_reports")
    reason = models.CharField(max_length=20, choices=Reason.choices)
    details = models.CharField(max_length=1000, blank=True, default="")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="reviewed_message_reports")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["message", "reporter"], name="unique_message_reporter")]


class MessageEdit(models.Model):
    """نسخه قبلی متن پیام؛ فقط برای اعضای مجاز همان گفتگو قابل مشاهده است."""
    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name="edit_history",
    )
    editor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="message_edits",
    )
    previous_body = models.TextField(max_length=5000)
    edited_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-edited_at", "-pk"]
        indexes = [
            models.Index(fields=["message", "edited_at"], name="msg_edit_history_idx"),
        ]
