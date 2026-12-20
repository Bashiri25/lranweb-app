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


class TeamRequestSerializer(serializers.ModelSerializer):
    requester_name = serializers.CharField(source="requester.display_name", read_only=True)
    reviewer_name = serializers.CharField(source="reviewed_by.display_name", read_only=True)

    class Meta:
        from .models import TeamRequest
        model = TeamRequest
        fields = ["public_id", "team", "requester", "requester_name", "category", "subject",
                  "description", "status", "reviewed_by", "reviewer_name", "decision_note",
                  "created_at", "updated_at", "reviewed_at"]
        read_only_fields = ["public_id", "team", "requester", "requester_name", "status",
                            "reviewed_by", "reviewer_name", "decision_note", "created_at",
                            "updated_at", "reviewed_at"]


class TeamMembershipSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.display_name", read_only=True)

    class Meta:
        from .models import TeamMembership
        model = TeamMembership
        fields = ["public_id", "user", "user_name", "role", "joined_at"]
        read_only_fields = fields


from .models import TeamExpenseRequest


class TeamExpenseRequestSerializer(serializers.ModelSerializer):
    requester_name = serializers.CharField(source="requester.display_name", read_only=True)
    reviewer_name = serializers.CharField(source="reviewed_by.display_name", read_only=True)
    payment_recorder_name = serializers.CharField(source="payment_recorded_by.display_name", read_only=True)

    class Meta:
        model = TeamExpenseRequest
        fields = ["public_id", "team", "requester", "requester_name", "title", "description",
                  "amount", "currency", "status", "reviewed_by", "reviewer_name", "decision_note",
                  "reviewed_at", "payment_reference", "payment_recorded_by", "payment_recorder_name",
                  "payment_recorded_at", "created_at", "updated_at"]
        read_only_fields = ["public_id", "team", "requester", "requester_name", "status", "reviewed_by",
                            "reviewer_name", "decision_note", "reviewed_at", "payment_reference",
                            "payment_recorded_by", "payment_recorder_name", "payment_recorded_at",
                            "created_at", "updated_at"]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("مبلغ باید بیشتر از صفر باشد.")
        return value

    def validate_currency(self, value):
        value = value.upper()
        if len(value) != 3 or not value.isalpha():
            raise serializers.ValidationError("واحد پول باید کد سه‌حرفی باشد.")
        return value


from .models import TeamBudget


class TeamBudgetSerializer(serializers.ModelSerializer):
    committed_amount = serializers.SerializerMethodField()

    class Meta:
        model = TeamBudget
        fields = ["limit_amount", "currency", "committed_amount", "updated_by", "updated_at"]
        read_only_fields = ["committed_amount", "updated_by", "updated_at"]

    def get_committed_amount(self, obj):
        from django.db.models import Sum
        return obj.team.expense_requests.filter(
            status__in=["pending", "approved", "paid_recorded"]
        ).aggregate(total=Sum("amount"))["total"] or 0

    def validate_limit_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("سقف بودجه باید بیشتر از صفر باشد.")
        return value

    def validate_currency(self, value):
        value = value.upper()
        if len(value) != 3 or not value.isalpha():
            raise serializers.ValidationError("واحد پول باید کد سه‌حرفی باشد.")
        return value


from .models import TeamTask, TeamMilestone


class TeamTaskSerializer(serializers.ModelSerializer):
    parent = serializers.SlugRelatedField(slug_field="public_id", queryset=TeamTask.objects.all(), required=False, allow_null=True)
    milestone = serializers.SlugRelatedField(slug_field="public_id", queryset=TeamMilestone.objects.all(), required=False, allow_null=True)
    blocked_by = serializers.SlugRelatedField(slug_field="public_id", queryset=TeamTask.objects.all(), many=True, required=False)
    assignee_name = serializers.CharField(source="assignee.display_name", read_only=True)
    creator_name = serializers.CharField(source="created_by.display_name", read_only=True)
    subtask_count = serializers.IntegerField(read_only=True)
    is_overdue = serializers.SerializerMethodField()
    dependencies_satisfied = serializers.SerializerMethodField()

    class Meta:
        model = TeamTask
        fields = ["public_id", "team", "parent", "milestone", "blocked_by", "title", "description", "status", "priority",
                  "assignee", "assignee_name", "created_by", "creator_name", "planned_start_at", "due_at", "estimated_minutes",
                  "completed_at", "subtask_count", "is_overdue", "dependencies_satisfied", "created_at", "updated_at"]
        read_only_fields = ["public_id", "team", "created_by", "creator_name", "assignee_name",
                            "completed_at", "subtask_count", "is_overdue", "dependencies_satisfied", "created_at", "updated_at"]

    def get_is_overdue(self, obj):
        from django.utils import timezone
        return bool(obj.due_at and obj.due_at < timezone.now() and obj.status not in [TeamTask.Status.DONE, TeamTask.Status.CANCELLED])

    def get_dependencies_satisfied(self, obj):
        return not obj.blocked_by.exclude(status=TeamTask.Status.DONE).exists()

    def validate(self, attrs):
        planned_start = attrs.get("planned_start_at", getattr(self.instance, "planned_start_at", None))
        due_at = attrs.get("due_at", getattr(self.instance, "due_at", None))
        if planned_start and due_at and due_at < planned_start:
            raise serializers.ValidationError({"due_at": "مهلت انجام نمی‌تواند قبل از زمان شروع برنامه‌ریزی‌شده باشد."})
        estimate = attrs.get("estimated_minutes", getattr(self.instance, "estimated_minutes", None))
        if estimate is not None and not 1 <= estimate <= 525600:
            raise serializers.ValidationError({"estimated_minutes": "زمان تخمینی باید بین ۱ تا ۵۲۵۶۰۰ دقیقه باشد."})
        return attrs


from .models import TeamTaskComment, TeamTaskActivity


class TeamTaskCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.display_name", read_only=True)

    class Meta:
        model = TeamTaskComment
        fields = ["public_id", "author", "author_name", "body", "created_at"]
        read_only_fields = ["public_id", "author", "author_name", "created_at"]

    def validate_body(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("متن دیدگاه نمی‌تواند خالی باشد.")
        return value


class TeamTaskActivitySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.display_name", read_only=True)

    class Meta:
        model = TeamTaskActivity
        fields = ["event_type", "details", "actor_name", "created_at"]
        read_only_fields = fields


from .models import TeamTaskTimeEntry


class TeamTaskTimeEntrySerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.display_name", read_only=True)

    class Meta:
        model = TeamTaskTimeEntry
        fields = ["public_id", "user", "user_name", "duration_minutes", "note", "created_at", "updated_at"]
        read_only_fields = ["public_id", "user", "user_name", "created_at", "updated_at"]

    def validate_duration_minutes(self, value):
        if value <= 0 or value > 10080:
            raise serializers.ValidationError("مدت زمان باید بین ۱ تا ۱۰۰۸۰ دقیقه باشد.")
        return value

    def validate_note(self, value):
        return value.strip()


class TeamMilestoneSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.display_name", read_only=True)
    task_count = serializers.IntegerField(read_only=True)
    completed_task_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = TeamMilestone
        fields = ["public_id", "title", "description", "due_at", "status", "created_by_name",
                  "task_count", "completed_task_count", "created_at", "updated_at"]
        read_only_fields = ["public_id", "created_by_name", "task_count", "completed_task_count", "created_at", "updated_at"]

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("عنوان نقطه عطف الزامی است.")
        return value
