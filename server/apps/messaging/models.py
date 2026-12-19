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

    class JoinPolicy(models.TextChoices):
        OPEN = "open", "عضویت آزاد"
        APPROVAL = "approval", "عضویت با تأیید مالک"
        INVITE_ONLY = "invite_only", "فقط با دعوت"

    conversation = models.OneToOneField(Conversation, on_delete=models.CASCADE, related_name="community_group")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="created_community_groups")
    description = models.TextField(blank=True, default="")
    group_type = models.CharField(max_length=24, choices=GroupType.choices, default=GroupType.CITY)
    join_policy = models.CharField(max_length=16, choices=JoinPolicy.choices, default=JoinPolicy.OPEN)
    city = models.CharField(max_length=100, blank=True, default="")
    class JoinPolicy(models.TextChoices):
        OPEN = "open", "عضویت آزاد"
        APPROVAL = "approval", "نیازمند تأیید مالک"
        INVITE_ONLY = "invite_only", "فقط با دعوت"

    join_policy = models.CharField(max_length=16, choices=JoinPolicy.choices, default=JoinPolicy.OPEN)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "گروه شهری"
        verbose_name_plural = "گروه‌های شهری"

    def __str__(self):
        return self.conversation.title or self.get_group_type_display()


class CommunityGroupInvitation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار"
        ACCEPTED = "accepted", "پذیرفته‌شده"
        DECLINED = "declined", "ردشده"
        CANCELLED = "cancelled", "لغوشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    group = models.ForeignKey(CommunityGroup, on_delete=models.CASCADE, related_name="invitations")
    invited_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="community_group_invitations")
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sent_community_group_invitations")
    message = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["group", "invited_user"], name="unique_group_invitation_user")
        ]


class CommunityGroupJoinRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"
        CANCELLED = "cancelled", "لغوشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    group = models.ForeignKey(CommunityGroup, on_delete=models.CASCADE, related_name="join_requests")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="community_group_join_requests")
    message = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    responded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_community_group_requests")
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["group", "user"], name="unique_group_join_request_user")
        ]
