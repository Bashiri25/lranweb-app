import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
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
    can_view_history = models.BooleanField(default=False)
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
    show_previous_messages_to_new_members = models.BooleanField(default=False)
    requires_approval = models.BooleanField(default=False)
    group_type = models.CharField(max_length=24, choices=GroupType.choices, default=GroupType.CITY)
    city = models.CharField(max_length=100, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "گروه شهری"
        verbose_name_plural = "گروه‌های شهری"

    def __str__(self):
        return self.conversation.title or self.get_group_type_display()


class CommunityGroupManager(models.Model):
    """کاربران دارای اختیار مدیریتی در یک گروه عمومی."""
    group = models.ForeignKey(
        CommunityGroup, on_delete=models.CASCADE, related_name="managers"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="managed_community_groups",
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="community_group_manager_assignments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["group", "user"],
                name="unique_community_group_manager",
            )
        ]


class CommunityGroupJoinRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأیید شده"
        REJECTED = "rejected", "رد شده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    group = models.ForeignKey(
        CommunityGroup, on_delete=models.CASCADE, related_name="join_requests"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="community_group_join_requests",
    )
    message = models.TextField(max_length=500, blank=True, default="")
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="reviewed_community_group_requests",
    )

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["group", "user"],
                condition=models.Q(status="pending"),
                name="one_pending_group_join_request",
            )
        ]


class CommunityGroupBan(models.Model):
    """Active ban record for a user in a single community group."""
    group = models.ForeignKey("CommunityGroup", on_delete=models.CASCADE, related_name="bans")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="community_group_bans")
    banned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="issued_community_group_bans")
    reason = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="revoked_community_group_bans",
    )
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["group", "user"],
                condition=models.Q(revoked_at__isnull=True),
                name="unique_active_group_ban",
            )
        ]


class CommunityGroupModerationLog(models.Model):
    class Action(models.TextChoices):
        REMOVE = "remove", "حذف از گروه"
        BAN = "ban", "مسدودسازی"
        UNBAN = "unban", "رفع مسدودسازی"
        MANAGER_ADD = "manager_add", "تعیین مدیر"
        MANAGER_REMOVE = "manager_remove", "لغو مدیریت"
        REQUEST_APPROVE = "request_approve", "تأیید درخواست عضویت"
        REQUEST_REJECT = "request_reject", "رد درخواست عضویت"

    group = models.ForeignKey("CommunityGroup", on_delete=models.CASCADE, related_name="moderation_logs")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="community_group_moderation_actions")
    target = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="community_group_moderation_events")
    action = models.CharField(max_length=20, choices=Action.choices)
    reason = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["group", "-created_at"], name="msg_grp_modlog_idx") ]

    def save(self, *args, **kwargs):
        if self.pk and CommunityGroupModerationLog.objects.filter(pk=self.pk).exists():
            raise ValidationError("سوابق مدیریتی گروه قابل ویرایش نیستند.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("سوابق مدیریتی گروه قابل حذف نیستند.")



class MessageEdit(models.Model):
    """نسخه قبلی متن پیام؛ فقط برای اعضای مجاز همان گفتگو قابل مشاهده است."""
    message = models.ForeignKey(
        Message, on_delete=models.CASCADE, related_name="edit_history"
    )
    editor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="message_edits"
    )
    previous_body = models.TextField(max_length=5000)
    edited_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-edited_at", "-pk"]
        indexes = [
            models.Index(fields=["message", "edited_at"], name="msg_edit_history_idx"),
        ]

    def save(self, *args, **kwargs):
        if self.pk and MessageEdit.objects.filter(pk=self.pk).exists():
            raise ValidationError("تاریخچه ویرایش پیام قابل تغییر نیست.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("تاریخچه ویرایش پیام قابل حذف نیست.")
