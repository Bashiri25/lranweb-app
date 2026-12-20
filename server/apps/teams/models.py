import uuid
from django.conf import settings
from django.db import models
from apps.ideas.models import Idea

class TeamRole(models.TextChoices):
    OWNER = "owner", "مالک"
    LEAD = "lead", "سرپرست"
    MEMBER = "member", "عضو"

class CollaborationType(models.TextChoices):
    REMOTE = "remote", "دورکاری"
    ONSITE = "onsite", "حضوری"
    HYBRID = "hybrid", "ترکیبی"

class Team(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    idea = models.OneToOneField(Idea, on_delete=models.CASCADE, related_name="team")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_teams")
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    collaboration_type = models.CharField(max_length=10, choices=CollaborationType.choices, default=CollaborationType.REMOTE)
    is_open = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class TeamInvitation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار"
        ACCEPTED = "accepted", "پذیرفته‌شده"
        DECLINED = "declined", "ردشده"
        CANCELLED = "cancelled", "لغوشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="invitations")
    invited_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_invitations")
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sent_team_invitations")
    message = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["team", "invited_user"], name="unique_team_invitation_user")]
        ordering = ["-created_at"]

class TeamMembership(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_memberships")
    role = models.CharField(max_length=10, choices=TeamRole.choices, default=TeamRole.MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["team", "user"], name="unique_team_member")]
        ordering = ["joined_at"]


class TeamRequest(models.Model):
    """Employee requests routed to team owner and designated leads."""
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="requests")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="team_requests")
    category = models.CharField(max_length=32, default="general")
    subject = models.CharField(max_length=160)
    description = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="reviewed_team_requests")
    decision_note = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["team", "status", "created_at"], name="team_req_status_created_idx")]
        constraints = [
            models.UniqueConstraint(fields=["team", "requester"], condition=models.Q(status="pending"),
                                    name="unique_pending_team_requester"),
        ]


class TeamExpenseRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"
        PAID_RECORDED = "paid_recorded", "پرداخت ثبت‌شده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="expense_requests")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="team_expense_requests")
    title = models.CharField(max_length=160)
    description = models.TextField()
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="IRR")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="reviewed_team_expenses")
    decision_note = models.CharField(max_length=500, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    payment_reference = models.CharField(max_length=160, blank=True)
    payment_recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="recorded_team_expense_payments")
    payment_recorded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["team", "status", "created_at"], name="team_exp_status_created_idx")]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="team_expense_amount_positive"),
        ]


class TeamBudget(models.Model):
    team = models.OneToOneField(Team, on_delete=models.CASCADE, related_name="budget")
    limit_amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="IRR")
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="team_budgets_updated")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(limit_amount__gt=0), name="team_budget_limit_positive")]


class TeamBudgetChange(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="budget_changes")
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="team_budget_changes")
    previous_limit = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    new_limit = models.DecimalField(max_digits=14, decimal_places=2)
    previous_currency = models.CharField(max_length=3, blank=True)
    new_currency = models.CharField(max_length=3)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class TeamTask(models.Model):
    """Task board items for a team, with a single optional subtask level."""
    class Status(models.TextChoices):
        TODO = "todo", "برای انجام"
        IN_PROGRESS = "in_progress", "در حال انجام"
        BLOCKED = "blocked", "متوقف‌شده"
        DONE = "done", "انجام‌شده"
        CANCELLED = "cancelled", "لغوشده"

    class Priority(models.TextChoices):
        LOW = "low", "کم"
        NORMAL = "normal", "معمولی"
        HIGH = "high", "زیاد"
        URGENT = "urgent", "فوری"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="tasks")
    parent = models.ForeignKey("self", on_delete=models.CASCADE, null=True, blank=True, related_name="subtasks")
    milestone = models.ForeignKey("TeamMilestone", on_delete=models.SET_NULL, null=True, blank=True, related_name="tasks")
    blocked_by = models.ManyToManyField("self", symmetrical=False, blank=True, related_name="blocks")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.TODO)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.NORMAL)
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_team_tasks")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_team_tasks")
    planned_start_at = models.DateTimeField(null=True, blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    estimated_minutes = models.PositiveIntegerField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-priority", "due_at", "-created_at"]
        indexes = [
            models.Index(fields=["team", "status", "due_at"], name="team_task_board_idx"),
            models.Index(fields=["assignee", "status"], name="team_task_assignee_idx"),
        ]
        constraints = [
            models.CheckConstraint(condition=~models.Q(parent=models.F("id")), name="team_task_not_own_parent"),
        ]

    def __str__(self):
        return self.title


class TeamTaskComment(models.Model):
    """Append-only discussion attached to a team task."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    task = models.ForeignKey(TeamTask, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="team_task_comments")
    body = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["task", "created_at"], name="task_comment_timeline_idx")]


class TeamTaskActivity(models.Model):
    """Immutable event history for important task changes."""
    class EventType(models.TextChoices):
        CREATED = "created", "ایجاد وظیفه"
        STATUS_CHANGED = "status_changed", "تغییر وضعیت"
        COMMENTED = "commented", "ثبت دیدگاه"
        ASSIGNEE_CHANGED = "assignee_changed", "تغییر مسئول"
        DUE_DATE_CHANGED = "due_date_changed", "تغییر مهلت"

    task = models.ForeignKey(TeamTask, on_delete=models.CASCADE, related_name="activity")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="team_task_activity")
    event_type = models.CharField(max_length=24, choices=EventType.choices)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["task", "-created_at"], name="task_activity_timeline_idx")]


class TeamTaskTimeEntry(models.Model):
    """A member's manually recorded effort on a team task."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    task = models.ForeignKey(TeamTask, on_delete=models.CASCADE, related_name="time_entries")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="team_task_time_entries")
    duration_minutes = models.PositiveIntegerField()
    note = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["task", "created_at"], name="task_time_entry_idx")]
        constraints = [models.CheckConstraint(condition=models.Q(duration_minutes__gt=0), name="task_time_duration_positive")]


class TeamMilestone(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "برنامه‌ریزی‌شده"
        IN_PROGRESS = "in_progress", "در حال انجام"
        COMPLETED = "completed", "تکمیل‌شده"
        CANCELLED = "cancelled", "لغوشده"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="milestones")
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PLANNED)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_team_milestones")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["due_at", "created_at"]
        indexes = [models.Index(fields=["team", "status", "due_at"], name="team_milestone_board_idx")]

    def __str__(self):
        return self.title
