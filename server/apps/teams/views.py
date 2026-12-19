from django.db.models import Q, Count
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ideas.models import Idea
from .models import Team, TeamInvitation, TeamMembership
from .serializers import TeamSerializer, InvitationSerializer, InvitationCreateSerializer

class TeamListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Team.objects.filter(
            Q(is_open=True) | Q(owner=self.request.user) | Q(memberships__user=self.request.user)
        ).annotate(member_count=Count("memberships", distinct=True)).distinct()
    def perform_create(self, serializer):
        idea_id = self.request.data.get("idea")
        try: idea = Idea.objects.get(id=idea_id, owner=self.request.user)
        except (Idea.DoesNotExist, ValueError, TypeError): raise PermissionDenied("فقط مالک ایده می‌تواند برای آن تیم بسازد.")
        if Team.objects.filter(idea=idea).exists():
            raise ValidationError("برای این ایده قبلاً تیم ساخته شده است.")
        serializer.save(idea=idea, owner=self.request.user)

class TeamDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"
    def get_queryset(self):
        return Team.objects.filter(
            Q(is_open=True) | Q(owner=self.request.user) | Q(memberships__user=self.request.user)
        ).annotate(member_count=Count("memberships", distinct=True)).distinct()
    def perform_update(self, serializer):
        if self.get_object().owner_id != self.request.user.id:
            raise PermissionDenied("فقط مالک تیم می‌تواند آن را ویرایش کند.")
        serializer.save()

class TeamInvitationListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    def _team(self):
        try: team = Team.objects.get(public_id=self.kwargs["team_id"])
        except Team.DoesNotExist: raise NotFound("تیم پیدا نشد.")
        if team.owner_id != self.request.user.id and not TeamMembership.objects.filter(
            team=team, user=self.request.user, role__in=["owner", "lead"]
        ).exists():
            raise PermissionDenied("اجازه مدیریت دعوت‌نامه‌های این تیم را نداری.")
        return team
    def get_queryset(self):
        return TeamInvitation.objects.filter(team=self._team()).select_related("invited_user", "invited_by")
    def get_serializer_class(self):
        return InvitationCreateSerializer if self.request.method == "POST" else InvitationSerializer
    def create(self, request, *args, **kwargs):
        team = self._team()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invited = serializer.validated_data["invited_user"]
        if invited.id == request.user.id:
            raise ValidationError("نمی‌توانی خودت را دعوت کنی.")
        existing = TeamInvitation.objects.filter(team=team, invited_user=invited).first()
        if existing:
            if existing.status == TeamInvitation.Status.PENDING:
                raise ValidationError("برای این کاربر دعوت‌نامه در انتظار وجود دارد.")
            existing.status = TeamInvitation.Status.PENDING
            existing.invited_by = request.user
            existing.message = serializer.validated_data.get("message", "")
            existing.responded_at = None
            existing.created_at = timezone.now()
            existing.save(update_fields=["status", "invited_by", "message", "responded_at", "created_at"])
            return Response(InvitationSerializer(existing).data, status=200)
        invitation = serializer.save(team=team, invited_by=request.user)
        return Response(InvitationSerializer(invitation).data, status=201)

class InvitationRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try: invitation = TeamInvitation.objects.get(public_id=public_id, invited_user=request.user)
        except TeamInvitation.DoesNotExist: raise NotFound("دعوت‌نامه پیدا نشد.")
        if invitation.status != TeamInvitation.Status.PENDING:
            raise ValidationError("این دعوت‌نامه قبلاً پاسخ داده شده است.")
        decision = request.data.get("decision")
        if decision == "accept":
            invitation.status = TeamInvitation.Status.ACCEPTED
            invitation.responded_at = timezone.now()
            invitation.save(update_fields=["status", "responded_at"])
            TeamMembership.objects.get_or_create(team=invitation.team, user=request.user)
        elif decision == "decline":
            invitation.status = TeamInvitation.Status.DECLINED
            invitation.responded_at = timezone.now()
            invitation.save(update_fields=["status", "responded_at"])
        else:
            raise ValidationError({"decision": "مقدار accept یا decline مجاز است."})
        return Response(InvitationSerializer(invitation).data)


from django.db import transaction
from .models import TeamRequest, TeamRole
from .serializers import TeamRequestSerializer


class TeamRequestListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _team(self):
        try:
            return Team.objects.get(public_id=self.kwargs["team_id"])
        except Team.DoesNotExist:
            raise NotFound("تیم پیدا نشد.")

    def get_queryset(self):
        team = self._team()
        is_manager = team.owner_id == self.request.user.id or TeamMembership.objects.filter(
            team=team, user=self.request.user, role__in=[TeamRole.OWNER, TeamRole.LEAD]
        ).exists()
        if is_manager:
            return TeamRequest.objects.filter(team=team).select_related("requester", "reviewed_by")
        return TeamRequest.objects.filter(team=team, requester=self.request.user).select_related("requester")

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        initial_team = self._team()
        team = Team.objects.select_for_update().get(pk=initial_team.pk)
        if not TeamMembership.objects.filter(team=team, user=request.user).exists():
            raise PermissionDenied("ثبت درخواست فقط برای اعضای تیم امکان‌پذیر است.")
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if TeamRequest.objects.filter(team=team, requester=request.user, status=TeamRequest.Status.PENDING).exists():
            raise ValidationError("یک درخواست در انتظار بررسی داری؛ ابتدا نتیجه آن مشخص شود.")
        instance = serializer.save(team=team, requester=request.user)
        manager_ids = set(TeamMembership.objects.filter(
            team=team, role=TeamRole.LEAD
        ).values_list("user_id", flat=True)) | {team.owner_id}
        _notify_users(manager_ids, request.user, "درخواست جدید از عضو تیم",
                      instance.subject, "team_request", instance.public_id)
        return Response(self.get_serializer(instance).data, status=201)


class TeamRequestReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        initial = TeamRequest.objects.filter(public_id=public_id).only("team_id").first()
        if not initial:
            raise NotFound("درخواست پیدا نشد.")
        team = Team.objects.select_for_update().get(pk=initial.team_id)
        item = TeamRequest.objects.select_for_update().select_related("requester").get(public_id=public_id)
        is_manager = team.owner_id == request.user.id or TeamMembership.objects.filter(
            team=team, user=request.user, role__in=[TeamRole.OWNER, TeamRole.LEAD]
        ).exists()
        if not is_manager:
            raise PermissionDenied("فقط مالک یا سرپرست تیم می‌تواند درخواست را بررسی کند.")
        if item.status != TeamRequest.Status.PENDING:
            raise ValidationError("این درخواست قبلاً بررسی شده است.")
        decision = request.data.get("decision")
        if decision not in ("approve", "reject"):
            raise ValidationError({"decision": "مقدار approve یا reject مجاز است."})
        item.status = TeamRequest.Status.APPROVED if decision == "approve" else TeamRequest.Status.REJECTED
        item.reviewed_by = request.user
        item.decision_note = str(request.data.get("note", "")).strip()[:500]
        item.reviewed_at = timezone.now()
        item.save(update_fields=["status", "reviewed_by", "decision_note", "reviewed_at", "updated_at"])
        decision_label = "تأیید شد" if decision == "approve" else "رد شد"
        _notify_user(item.requester, request.user, "نتیجه درخواست شما",
                     f"{item.subject}: {decision_label}", "team_request", item.public_id)
        return Response(TeamRequestSerializer(item).data)


from .serializers import TeamMembershipSerializer


class TeamMembershipListView(generics.ListAPIView):
    serializer_class = TeamMembershipSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        team = Team.objects.filter(public_id=self.kwargs["team_id"]).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != self.request.user.id and not TeamMembership.objects.filter(
            team=team, user=self.request.user, role=TeamRole.LEAD
        ).exists():
            raise PermissionDenied("فهرست اعضا فقط برای مالک و سرپرستان قابل مشاهده است.")
        return TeamMembership.objects.filter(team=team).select_related("user")


class TeamMembershipRoleView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def patch(self, request, team_id, membership_id):
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        Team.objects.select_for_update().get(pk=team.pk)
        if team.owner_id != request.user.id:
            raise PermissionDenied("فقط مالک تیم می‌تواند نقش اعضا را تغییر دهد.")
        membership = TeamMembership.objects.select_for_update().filter(
            team=team, public_id=membership_id
        ).first()
        if not membership:
            raise NotFound("عضویت پیدا نشد.")
        role = request.data.get("role")
        if role not in (TeamRole.LEAD, TeamRole.MEMBER):
            raise ValidationError({"role": "نقش مجاز فقط lead یا member است؛ مالکیت از این مسیر منتقل نمی‌شود."})
        membership.role = role
        membership.save(update_fields=["role"])
        _notify_user(membership.user, request.user, "نقش شما در تیم تغییر کرد",
                     f"نقش جدید: {membership.get_role_display()}", "team", team.public_id)
        return Response(TeamMembershipSerializer(membership).data)


class TeamMembershipRemoveView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def delete(self, request, team_id, membership_id):
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        Team.objects.select_for_update().get(pk=team.pk)
        if team.owner_id != request.user.id:
            raise PermissionDenied("فقط مالک تیم می‌تواند عضویت دیگران را لغو کند.")
        membership = TeamMembership.objects.select_for_update().filter(
            team=team, public_id=membership_id
        ).first()
        if not membership:
            raise NotFound("عضویت پیدا نشد.")
        membership.delete()
        return Response(status=204)


from .models import TeamExpenseRequest
from .serializers import TeamExpenseRequestSerializer, TeamBudgetSerializer


class TeamExpenseRequestListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamExpenseRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _team(self):
        team = Team.objects.filter(public_id=self.kwargs["team_id"]).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        return team

    def get_queryset(self):
        team = self._team()
        if team.owner_id == self.request.user.id:
            return TeamExpenseRequest.objects.filter(team=team).select_related(
                "requester", "reviewed_by", "payment_recorded_by"
            )
        return TeamExpenseRequest.objects.filter(team=team, requester=self.request.user).select_related(
            "requester", "reviewed_by", "payment_recorded_by"
        )

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        team = Team.objects.select_for_update().get(pk=self._team().pk)
        if not TeamMembership.objects.filter(team=team, user=request.user).exists():
            raise PermissionDenied("ثبت درخواست هزینه فقط برای اعضای تیم امکان‌پذیر است.")
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        budget = TeamBudget.objects.select_for_update().filter(team=team).first()
        if budget:
            if serializer.validated_data.get("currency", "IRR") != budget.currency:
                raise ValidationError({"currency": "واحد پول درخواست باید با واحد پول بودجه تیم یکسان باشد."})
            committed = TeamExpenseRequest.objects.filter(
                team=team, status__in=["pending", "approved", "paid_recorded"]
            ).aggregate(total=Sum("amount"))["total"] or 0
            if committed + serializer.validated_data["amount"] > budget.limit_amount:
                raise ValidationError({"amount": "این درخواست از سقف بودجه قابل‌استفاده تیم بیشتر است."})
        item = serializer.save(team=team, requester=request.user)
        _notify_users({team.owner_id}, request.user, "درخواست هزینه جدید", item.title,
                      "team_expense", item.public_id)
        return Response(self.get_serializer(item).data, status=201)


class TeamExpenseDecisionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        initial = TeamExpenseRequest.objects.filter(public_id=public_id).only("team_id").first()
        if not initial:
            raise NotFound("درخواست هزینه پیدا نشد.")
        team = Team.objects.select_for_update().get(pk=initial.team_id)
        item = TeamExpenseRequest.objects.select_for_update().get(public_id=public_id)
        if team.owner_id != request.user.id:
            raise PermissionDenied("تأیید یا رد درخواست هزینه فقط با مالک تیم است.")
        if item.status != TeamExpenseRequest.Status.PENDING:
            raise ValidationError("این درخواست قبلاً بررسی شده است.")
        decision = request.data.get("decision")
        if decision not in ("approve", "reject"):
            raise ValidationError({"decision": "مقدار approve یا reject مجاز است."})
        item.status = TeamExpenseRequest.Status.APPROVED if decision == "approve" else TeamExpenseRequest.Status.REJECTED
        item.reviewed_by = request.user
        item.decision_note = str(request.data.get("note", "")).strip()[:500]
        item.reviewed_at = timezone.now()
        item.save(update_fields=["status", "reviewed_by", "decision_note", "reviewed_at", "updated_at"])
        decision_label = "تأیید شد" if decision == "approve" else "رد شد"
        _notify_user(item.requester, request.user, "نتیجه درخواست هزینه",
                     f"{item.title}: {decision_label}", "team_expense", item.public_id)
        return Response(TeamExpenseRequestSerializer(item).data)


class TeamExpensePaymentRecordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        initial = TeamExpenseRequest.objects.filter(public_id=public_id).only("team_id").first()
        if not initial:
            raise NotFound("درخواست هزینه پیدا نشد.")
        team = Team.objects.select_for_update().get(pk=initial.team_id)
        item = TeamExpenseRequest.objects.select_for_update().get(public_id=public_id)
        if team.owner_id != request.user.id:
            raise PermissionDenied("ثبت سابقه پرداخت فقط با مالک تیم است.")
        if item.status != TeamExpenseRequest.Status.APPROVED:
            raise ValidationError("فقط درخواست تأییدشده را می‌توان به‌عنوان پرداخت ثبت کرد.")
        reference = str(request.data.get("payment_reference", "")).strip()
        if not reference:
            raise ValidationError({"payment_reference": "شناسه یا توضیح مستند پرداخت الزامی است."})
        item.status = TeamExpenseRequest.Status.PAID_RECORDED
        item.payment_reference = reference[:160]
        item.payment_recorded_by = request.user
        item.payment_recorded_at = timezone.now()
        item.save(update_fields=["status", "payment_reference", "payment_recorded_by", "payment_recorded_at", "updated_at"])
        _notify_user(item.requester, request.user, "پرداخت درخواست هزینه ثبت شد", item.title,
                     "team_expense", item.public_id)
        return Response(TeamExpenseRequestSerializer(item).data)


from django.db.models import Sum
from .models import TeamBudget


class TeamBudgetView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def get(self, request, team_id):
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != request.user.id and not TeamMembership.objects.filter(team=team, user=request.user).exists():
            raise PermissionDenied("فقط اعضای تیم به اطلاعات بودجه دسترسی دارند.")
        budget = TeamBudget.objects.filter(team=team).first()
        if not budget:
            return Response({"configured": False, "message": "برای این تیم هنوز بودجه‌ای تعیین نشده است."})
        return Response({"configured": True, **TeamBudgetSerializer(budget).data})

    @transaction.atomic
    def put(self, request, team_id):
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        team = Team.objects.select_for_update().get(pk=team.pk)
        if team.owner_id != request.user.id:
            raise PermissionDenied("تنظیم بودجه فقط در اختیار مالک تیم است.")
        existing = TeamBudget.objects.select_for_update().filter(team=team).first()
        serializer = TeamBudgetSerializer(data=request.data, instance=existing)
        serializer.is_valid(raise_exception=True)
        currency = serializer.validated_data.get("currency", existing.currency if existing else "IRR")
        committed = TeamExpenseRequest.objects.filter(
            team=team, status__in=["pending", "approved", "paid_recorded"]
        ).aggregate(total=Sum("amount"))["total"] or 0
        if existing and currency != existing.currency and committed:
            raise ValidationError("تا وقتی درخواست مالی فعال یا پرداخت‌شده وجود دارد، تغییر واحد پول بودجه مجاز نیست.")
        if currency != (existing.currency if existing else currency):
            committed = 0
        if serializer.validated_data["limit_amount"] < committed:
            raise ValidationError({"limit_amount": "سقف جدید از مجموع تعهدات مالی تیم کمتر است."})
        old_limit = existing.limit_amount if existing else None
        old_currency = existing.currency if existing else ""
        budget = serializer.save(team=team, updated_by=request.user)
        if old_limit != budget.limit_amount or old_currency != budget.currency:
            TeamBudgetChange.objects.create(team=team, changed_by=request.user, previous_limit=old_limit,
                new_limit=budget.limit_amount, previous_currency=old_currency, new_currency=budget.currency)
        return Response({"configured": True, **TeamBudgetSerializer(budget).data})


from .models import TeamBudgetChange


class TeamBudgetHistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, team_id):
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        allowed = team.owner_id == request.user.id or TeamMembership.objects.filter(team=team, user=request.user, role=TeamRole.LEAD).exists()
        if not allowed:
            raise PermissionDenied("تاریخچه بودجه فقط برای مالک و سرپرستان تیم قابل مشاهده است.")
        rows = TeamBudgetChange.objects.filter(team=team).select_related("changed_by")
        return Response([{"previous_limit": row.previous_limit, "new_limit": row.new_limit,
            "previous_currency": row.previous_currency, "new_currency": row.new_currency,
            "changed_by": row.changed_by.display_name, "created_at": row.created_at} for row in rows])


class TeamExpenseReportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, team_id):
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        allowed = team.owner_id == request.user.id or TeamMembership.objects.filter(team=team, user=request.user, role=TeamRole.LEAD).exists()
        if not allowed:
            raise PermissionDenied("گزارش مالی فقط برای مالک و سرپرستان تیم قابل مشاهده است.")
        expenses = TeamExpenseRequest.objects.filter(team=team)
        status_filter = request.query_params.get("status")
        if status_filter:
            valid = [choice[0] for choice in TeamExpenseRequest.Status.choices]
            if status_filter not in valid:
                raise ValidationError({"status": "وضعیت درخواست معتبر نیست."})
            expenses = expenses.filter(status=status_filter)
        currency = request.query_params.get("currency")
        if currency:
            expenses = expenses.filter(currency=currency.upper())
        from django.db.models import Count
        summary = expenses.values("currency", "status").annotate(total_amount=Sum("amount"), count=Count("id")).order_by("currency", "status")
        return Response({"summary": list(summary), "expenses": TeamExpenseRequestSerializer(
            expenses.select_related("requester", "reviewed_by", "payment_recorded_by"), many=True).data})


from django.db.models import Count
from .models import TeamTask
from .serializers import TeamTaskSerializer


class TeamTaskListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamTaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _team(self):
        team = Team.objects.filter(public_id=self.kwargs["team_id"]).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != self.request.user.id and not TeamMembership.objects.filter(
            team=team, user=self.request.user
        ).exists():
            raise PermissionDenied("فقط اعضای تیم به وظایف دسترسی دارند.")
        return team

    def get_queryset(self):
        team = self._team()
        queryset = TeamTask.objects.filter(team=team, parent__isnull=True).select_related(
            "assignee", "created_by"
        ).annotate(subtask_count=Count("subtasks"))
        status_filter = self.request.query_params.get("status")
        if status_filter:
            if status_filter not in [choice[0] for choice in TeamTask.Status.choices]:
                raise ValidationError({"status": "وضعیت وظیفه معتبر نیست."})
            queryset = queryset.filter(status=status_filter)
        priority_filter = self.request.query_params.get("priority")
        if priority_filter:
            if priority_filter not in [choice[0] for choice in TeamTask.Priority.choices]:
                raise ValidationError({"priority": "اولویت وظیفه معتبر نیست."})
            queryset = queryset.filter(priority=priority_filter)
        assignee_filter = self.request.query_params.get("assignee")
        if assignee_filter:
            queryset = queryset.filter(assignee__public_id=assignee_filter)
        return queryset

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        team = Team.objects.select_for_update().get(pk=self._team().pk)
        is_manager = team.owner_id == request.user.id or TeamMembership.objects.filter(
            team=team, user=request.user, role=TeamRole.LEAD
        ).exists()
        if not is_manager:
            raise PermissionDenied("فقط مالک یا سرپرست تیم می‌تواند وظیفه جدید بسازد.")
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignee = serializer.validated_data.get("assignee")
        if assignee and assignee.id != team.owner_id and not TeamMembership.objects.filter(
            team=team, user=assignee
        ).exists():
            raise ValidationError({"assignee": "مسئول وظیفه باید عضو همین تیم باشد."})
        milestone = serializer.validated_data.get("milestone")
        blockers = serializer.validated_data.get("blocked_by", [])
        _validate_task_blockers(team, blockers)
        if milestone and milestone.team_id != team.id:
            raise ValidationError({"milestone": "نقطه عطف باید متعلق به همین تیم باشد."})
        parent = serializer.validated_data.get("parent")
        if parent and (parent.team_id != team.id or parent.parent_id is not None):
            raise ValidationError({"parent": "زیروظیفه باید به یک وظیفه اصلی از همین تیم متصل باشد."})
        task = serializer.save(team=team, created_by=request.user)
        TeamTaskActivity.objects.create(
            task=task, actor=request.user, event_type=TeamTaskActivity.EventType.CREATED,
            details={"title": task.title}
        )
        if task.assignee_id and task.assignee_id != request.user.id:
            _notify_user(task.assignee, request.user, "وظیفه جدید به شما واگذار شد", task.title,
                         "team_task", task.public_id)
        return Response(self.get_serializer(task).data, status=201)


class TeamTaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TeamTaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"

    def get_queryset(self):
        team = Team.objects.filter(public_id=self.kwargs["team_id"]).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != self.request.user.id and not TeamMembership.objects.filter(
            team=team, user=self.request.user
        ).exists():
            raise NotFound("وظیفه پیدا نشد.")
        return TeamTask.objects.filter(team=team).select_related("assignee", "created_by").annotate(
            subtask_count=Count("subtasks")
        )

    def _can_manage(self, task):
        team = task.team
        return team.owner_id == self.request.user.id or TeamMembership.objects.filter(
            team=team, user=self.request.user, role=TeamRole.LEAD
        ).exists() or task.created_by_id == self.request.user.id

    def update(self, request, *args, **kwargs):
        task = self.get_object()
        if not self._can_manage(task):
            raise PermissionDenied("فقط مالک، سرپرست یا ایجادکننده وظیفه می‌تواند جزئیات آن را ویرایش کند.")
        serializer = self.get_serializer(task, data=request.data, partial=kwargs.pop("partial", False))
        serializer.is_valid(raise_exception=True)
        assignee = serializer.validated_data.get("assignee", task.assignee)
        if assignee and assignee.id != task.team.owner_id and not TeamMembership.objects.filter(
            team=task.team, user=assignee
        ).exists():
            raise ValidationError({"assignee": "مسئول وظیفه باید عضو همین تیم باشد."})
        milestone = serializer.validated_data.get("milestone", task.milestone)
        blockers = serializer.validated_data.get("blocked_by", list(task.blocked_by.all()))
        _validate_task_blockers(task.team, blockers, task=task)
        if milestone and milestone.team_id != task.team_id:
            raise ValidationError({"milestone": "نقطه عطف باید متعلق به همین تیم باشد."})
        parent = serializer.validated_data.get("parent", task.parent)
        if parent and (parent.team_id != task.team_id or parent.parent_id is not None or parent.pk == task.pk):
            raise ValidationError({"parent": "ساختار زیروظیفه معتبر نیست."})
        old_status, old_assignee_id, old_due_at = task.status, task.assignee_id, task.due_at
        serializer.save()
        if old_assignee_id != task.assignee_id and task.assignee_id and task.assignee_id != request.user.id:
            _notify_user(task.assignee, request.user, "وظیفه‌ای به شما واگذار شد", task.title,
                         "team_task", task.public_id)
        if old_assignee_id != task.assignee_id:
            TeamTaskActivity.objects.create(task=task, actor=request.user,
                event_type=TeamTaskActivity.EventType.ASSIGNEE_CHANGED,
                details={"previous_assignee_id": old_assignee_id, "new_assignee_id": task.assignee_id})
        if old_due_at != task.due_at:
            TeamTaskActivity.objects.create(task=task, actor=request.user,
                event_type=TeamTaskActivity.EventType.DUE_DATE_CHANGED,
                details={"previous_due_at": old_due_at.isoformat() if old_due_at else None,
                         "new_due_at": task.due_at.isoformat() if task.due_at else None})
            recipients = {task.created_by_id, task.assignee_id} - {request.user.id, None}
            due_label = task.due_at.strftime("%Y-%m-%d %H:%M") if task.due_at else "بدون مهلت"
            _notify_users(recipients, request.user, "مهلت یک وظیفه تغییر کرد",
                          f"{task.title}: {due_label}", "team_task", task.public_id)
        if old_status != task.status:
            TeamTaskActivity.objects.create(task=task, actor=request.user,
                event_type=TeamTaskActivity.EventType.STATUS_CHANGED,
                details={"from": old_status, "to": task.status})
            recipients = {task.created_by_id, task.assignee_id} - {request.user.id, None}
            _notify_users(recipients, request.user, "وضعیت وظیفه تغییر کرد",
                          f"{task.title}: {task.get_status_display()}", "team_task", task.public_id)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        task = self.get_object()
        if not self._can_manage(task):
            raise PermissionDenied("حذف وظیفه فقط با مالک، سرپرست یا ایجادکننده آن است.")
        task.delete()
        return Response(status=204)


class TeamTaskStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        task = TeamTask.objects.select_for_update().filter(public_id=public_id).select_related("team").first()
        if not task:
            raise NotFound("وظیفه پیدا نشد.")
        user = request.user
        is_manager = task.team.owner_id == user.id or TeamMembership.objects.filter(
            team=task.team, user=user, role=TeamRole.LEAD
        ).exists()
        if not is_manager and task.assignee_id != user.id:
            raise PermissionDenied("فقط مسئول وظیفه یا مدیر تیم می‌تواند وضعیت آن را تغییر دهد.")
        status = request.data.get("status")
        if status not in [choice[0] for choice in TeamTask.Status.choices]:
            raise ValidationError({"status": "وضعیت وظیفه معتبر نیست."})
        previous_status = task.status
        task.status = status
        task.completed_at = timezone.now() if status == TeamTask.Status.DONE else None
        task.save(update_fields=["status", "completed_at", "updated_at"])
        if previous_status != status:
            TeamTaskActivity.objects.create(task=task, actor=user,
                event_type=TeamTaskActivity.EventType.STATUS_CHANGED,
                details={"from": previous_status, "to": status})
            recipients = {task.created_by_id, task.assignee_id} - {user.id, None}
            _notify_users(recipients, user, "وضعیت وظیفه تغییر کرد",
                          f"{task.title}: {task.get_status_display()}", "team_task", task.public_id)
        return Response(TeamTaskSerializer(task).data)


class TeamTaskSubtaskListView(generics.ListAPIView):
    serializer_class = TeamTaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        task = TeamTask.objects.filter(public_id=self.kwargs["public_id"]).select_related("team").first()
        if not task:
            raise NotFound("وظیفه پیدا نشد.")
        if task.team.owner_id != self.request.user.id and not TeamMembership.objects.filter(
            team=task.team, user=self.request.user
        ).exists():
            raise NotFound("وظیفه پیدا نشد.")
        return TeamTask.objects.filter(parent=task).select_related("assignee", "created_by").annotate(
            subtask_count=Count("subtasks")
        )


from .models import TeamTaskComment, TeamTaskActivity
from .serializers import TeamTaskCommentSerializer, TeamTaskActivitySerializer


def _task_member_or_404(task, user):
    if task.team.owner_id != user.id and not TeamMembership.objects.filter(team=task.team, user=user).exists():
        raise NotFound("وظیفه پیدا نشد.")


class TeamTaskCommentListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamTaskCommentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _task(self):
        task = TeamTask.objects.select_related("team").filter(
            public_id=self.kwargs["public_id"], team__public_id=self.kwargs["team_id"]
        ).first()
        if not task:
            raise NotFound("وظیفه پیدا نشد.")
        _task_member_or_404(task, self.request.user)
        return task

    def get_queryset(self):
        return TeamTaskComment.objects.filter(task=self._task()).select_related("author")

    def perform_create(self, serializer):
        task = self._task()
        comment = serializer.save(task=task, author=self.request.user)
        TeamTaskActivity.objects.create(
            task=task, actor=self.request.user,
            event_type=TeamTaskActivity.EventType.COMMENTED,
            details={"comment_id": str(comment.public_id)}
        )
        recipients = {task.created_by_id, task.assignee_id} - {self.request.user.id, None}
        _notify_users(recipients, self.request.user, "دیدگاه جدید برای وظیفه",
                      task.title, "team_task", task.public_id)


class TeamTaskCommentDeleteView(generics.DestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"
    lookup_url_kwarg = "comment_id"

    def get_queryset(self):
        return TeamTaskComment.objects.filter(
            task__public_id=self.kwargs["public_id"],
            task__team__public_id=self.kwargs["team_id"]
        ).select_related("task__team", "author")

    def destroy(self, request, *args, **kwargs):
        comment = self.get_object()
        _task_member_or_404(comment.task, request.user)
        is_manager = comment.task.team.owner_id == request.user.id or TeamMembership.objects.filter(
            team=comment.task.team, user=request.user, role=TeamRole.LEAD
        ).exists()
        if comment.author_id != request.user.id and not is_manager:
            raise PermissionDenied("فقط نویسنده دیدگاه یا مدیر تیم می‌تواند آن را حذف کند.")
        comment.delete()
        return Response(status=204)


class TeamTaskActivityListView(generics.ListAPIView):
    serializer_class = TeamTaskActivitySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        task = TeamTask.objects.select_related("team").filter(
            public_id=self.kwargs["public_id"], team__public_id=self.kwargs["team_id"]
        ).first()
        if not task:
            raise NotFound("وظیفه پیدا نشد.")
        _task_member_or_404(task, self.request.user)
        return TeamTaskActivity.objects.filter(task=task).select_related("actor")


from .models import TeamTaskTimeEntry
from .serializers import TeamTaskTimeEntrySerializer


class TeamTaskTimeEntryListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamTaskTimeEntrySerializer
    permission_classes = [permissions.IsAuthenticated]

    def _task(self):
        task = TeamTask.objects.select_related("team").filter(
            public_id=self.kwargs["public_id"], team__public_id=self.kwargs["team_id"]
        ).first()
        if not task:
            raise NotFound("وظیفه پیدا نشد.")
        _task_member_or_404(task, self.request.user)
        return task

    def get_queryset(self):
        return TeamTaskTimeEntry.objects.filter(task=self._task()).select_related("user")

    @transaction.atomic
    def perform_create(self, serializer):
        task = TeamTask.objects.select_for_update().select_related("team").filter(
            public_id=self.kwargs["public_id"], team__public_id=self.kwargs["team_id"]
        ).first()
        if not task:
            raise NotFound("وظیفه پیدا نشد.")
        _task_member_or_404(task, self.request.user)
        serializer.save(task=task, user=self.request.user)


class TeamTaskTimeEntryDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TeamTaskTimeEntrySerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"
    lookup_url_kwarg = "entry_id"

    def get_queryset(self):
        return TeamTaskTimeEntry.objects.filter(
            task__public_id=self.kwargs["public_id"], task__team__public_id=self.kwargs["team_id"]
        ).select_related("task__team", "user")

    def _authorize(self, entry):
        _task_member_or_404(entry.task, self.request.user)
        is_manager = entry.task.team.owner_id == self.request.user.id or TeamMembership.objects.filter(
            team=entry.task.team, user=self.request.user, role=TeamRole.LEAD
        ).exists()
        if entry.user_id != self.request.user.id and not is_manager:
            raise PermissionDenied("فقط ثبت‌کننده یا مدیر تیم می‌تواند این زمان را ویرایش یا حذف کند.")

    def retrieve(self, request, *args, **kwargs):
        entry = self.get_object()
        _task_member_or_404(entry.task, request.user)
        return Response(self.get_serializer(entry).data)

    def update(self, request, *args, **kwargs):
        entry = self.get_object()
        self._authorize(entry)
        serializer = self.get_serializer(entry, data=request.data, partial=kwargs.pop("partial", False))
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        entry = self.get_object()
        self._authorize(entry)
        entry.delete()
        return Response(status=204)


class TeamTaskTimeReportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, team_id):
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        allowed = team.owner_id == request.user.id or TeamMembership.objects.filter(
            team=team, user=request.user, role=TeamRole.LEAD
        ).exists()
        if not allowed:
            raise PermissionDenied("گزارش زمان فقط برای مالک و سرپرستان تیم قابل مشاهده است.")
        entries = TeamTaskTimeEntry.objects.filter(task__team=team)
        by_member = list(entries.values("user__public_id", "user__display_name").annotate(
            total_minutes=Sum("duration_minutes"), entry_count=Count("id")
        ).order_by("-total_minutes"))
        by_task = list(entries.values("task__public_id", "task__title").annotate(
            total_minutes=Sum("duration_minutes"), entry_count=Count("id")
        ).order_by("-total_minutes"))
        total = entries.aggregate(total_minutes=Sum("duration_minutes"))["total_minutes"] or 0
        return Response({"total_minutes": total, "total_hours": round(total / 60, 2),
                         "by_member": by_member, "by_task": by_task})


from django.db.models import Count, Q
from .models import TeamMilestone
from .serializers import TeamMilestoneSerializer


def _team_manager_or_403(team, user):
    if team.owner_id != user.id and not TeamMembership.objects.filter(team=team, user=user, role=TeamRole.LEAD).exists():
        raise PermissionDenied("این عملیات فقط برای مالک یا سرپرست تیم مجاز است.")


class TeamMilestoneListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamMilestoneSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _team(self):
        team = Team.objects.filter(public_id=self.kwargs["team_id"]).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != self.request.user.id and not TeamMembership.objects.filter(team=team, user=self.request.user).exists():
            raise NotFound("تیم پیدا نشد.")
        return team

    def get_queryset(self):
        return TeamMilestone.objects.filter(team=self._team()).annotate(
            task_count=Count("tasks", distinct=True),
            completed_task_count=Count("tasks", filter=Q(tasks__status=TeamTask.Status.DONE), distinct=True),
        )

    def create(self, request, *args, **kwargs):
        team = self._team()
        _team_manager_or_403(team, request.user)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        milestone = serializer.save(team=team, created_by=request.user)
        milestone = self.get_queryset().get(pk=milestone.pk)
        return Response(self.get_serializer(milestone).data, status=201)


class TeamMilestoneDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TeamMilestoneSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"

    def get_queryset(self):
        team = Team.objects.filter(public_id=self.kwargs["team_id"]).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != self.request.user.id and not TeamMembership.objects.filter(team=team, user=self.request.user).exists():
            raise NotFound("تیم پیدا نشد.")
        return TeamMilestone.objects.filter(team=team).annotate(
            task_count=Count("tasks", distinct=True),
            completed_task_count=Count("tasks", filter=Q(tasks__status=TeamTask.Status.DONE), distinct=True),
        )

    def update(self, request, *args, **kwargs):
        milestone = self.get_object()
        _team_manager_or_403(milestone.team, request.user)
        serializer = self.get_serializer(milestone, data=request.data, partial=kwargs.pop("partial", False))
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        milestone = self.get_object()
        _team_manager_or_403(milestone.team, request.user)
        milestone.delete()
        return Response(status=204)


def _validate_task_blockers(team, blockers, task=None):
    for blocker in blockers:
        if blocker.team_id != team.id:
            raise ValidationError({"blocked_by": "همه وظایف وابسته باید متعلق به همین تیم باشند."})
        if task and blocker.pk == task.pk:
            raise ValidationError({"blocked_by": "یک وظیفه نمی‌تواند به خودش وابسته باشد."})
    if task:
        # Follow each proposed blocker backwards; reaching this task would create a cycle.
        pending = list(blockers)
        visited = set()
        while pending:
            current = pending.pop()
            if current.pk in visited:
                continue
            visited.add(current.pk)
            if current.pk == task.pk:
                raise ValidationError({"blocked_by": "این وابستگی باعث ایجاد چرخه در برنامه وظایف می‌شود."})
            pending.extend(current.blocked_by.all())
    return None


from django.utils.dateparse import parse_datetime


class TeamScheduleView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, team_id):
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != request.user.id and not TeamMembership.objects.filter(team=team, user=request.user).exists():
            raise NotFound("تیم پیدا نشد.")

        tasks = TeamTask.objects.filter(team=team).select_related(
            "assignee", "created_by", "milestone"
        ).prefetch_related("blocked_by").annotate(subtask_count=Count("subtasks"))

        start_value = request.query_params.get("from")
        end_value = request.query_params.get("to")
        start_at = parse_datetime(start_value) if start_value else None
        end_at = parse_datetime(end_value) if end_value else None
        if start_value and not start_at:
            raise ValidationError({"from": "زمان شروع بازه باید تاریخ معتبر ISO-8601 باشد."})
        if end_value and not end_at:
            raise ValidationError({"to": "زمان پایان بازه باید تاریخ معتبر ISO-8601 باشد."})
        if start_at and timezone.is_naive(start_at):
            start_at = timezone.make_aware(start_at, timezone.get_current_timezone())
        if end_at and timezone.is_naive(end_at):
            end_at = timezone.make_aware(end_at, timezone.get_current_timezone())
        if start_at and end_at and end_at < start_at:
            raise ValidationError({"to": "پایان بازه نمی‌تواند قبل از شروع آن باشد."})
        if start_at:
            tasks = tasks.filter(Q(planned_start_at__gte=start_at) | Q(due_at__gte=start_at) | Q(planned_start_at__isnull=True, due_at__isnull=True))
        if end_at:
            tasks = tasks.filter(Q(planned_start_at__lte=end_at) | Q(due_at__lte=end_at) | Q(planned_start_at__isnull=True, due_at__isnull=True))

        status_value = request.query_params.get("status")
        if status_value:
            if status_value not in [choice[0] for choice in TeamTask.Status.choices]:
                raise ValidationError({"status": "وضعیت وظیفه معتبر نیست."})
            tasks = tasks.filter(status=status_value)

        task_list = list(tasks.order_by("planned_start_at", "due_at", "-priority"))
        serialized = TeamTaskSerializer(task_list, many=True).data
        now = timezone.now()
        all_team_tasks = TeamTask.objects.filter(team=team)
        overdue_count = all_team_tasks.filter(due_at__lt=now).exclude(status__in=[TeamTask.Status.DONE, TeamTask.Status.CANCELLED]).count()
        unscheduled_count = all_team_tasks.filter(planned_start_at__isnull=True, due_at__isnull=True).exclude(status__in=[TeamTask.Status.DONE, TeamTask.Status.CANCELLED]).count()
        blocked_count = all_team_tasks.filter(blocked_by__status__in=[TeamTask.Status.TODO, TeamTask.Status.IN_PROGRESS, TeamTask.Status.BLOCKED, TeamTask.Status.CANCELLED]).distinct().exclude(status__in=[TeamTask.Status.DONE, TeamTask.Status.CANCELLED]).count()
        return Response({
            "items": serialized,
            "summary": {
                "total_tasks": len(task_list),
                "overdue_tasks": overdue_count,
                "unscheduled_tasks": unscheduled_count,
                "waiting_on_dependencies": blocked_count,
            },
        })


from django.contrib.auth import get_user_model


class TeamPerformanceDashboardView(APIView):
    """Manager-only operational overview combining delivery, effort and spending."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, team_id):
        from django.db.models import Sum, Count
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        is_team_member = team.owner_id == request.user.id or TeamMembership.objects.filter(
            team=team, user=request.user
        ).exists()
        if not is_team_member:
            raise NotFound("تیم پیدا نشد.")
        is_manager = team.owner_id == request.user.id or TeamMembership.objects.filter(
            team=team, user=request.user, role=TeamRole.LEAD
        ).exists()
        if not is_manager:
            raise PermissionDenied("داشبورد عملکرد فقط برای مالک و سرپرستان تیم قابل مشاهده است.")

        tasks = TeamTask.objects.filter(team=team)
        active_tasks = tasks.exclude(status__in=[TeamTask.Status.DONE, TeamTask.Status.CANCELLED])
        now = timezone.now()
        task_summary = {
            "total": tasks.count(),
            "todo": tasks.filter(status=TeamTask.Status.TODO).count(),
            "in_progress": tasks.filter(status=TeamTask.Status.IN_PROGRESS).count(),
            "blocked": tasks.filter(status=TeamTask.Status.BLOCKED).count(),
            "completed": tasks.filter(status=TeamTask.Status.DONE).count(),
            "cancelled": tasks.filter(status=TeamTask.Status.CANCELLED).count(),
            "overdue": active_tasks.filter(due_at__lt=now).count(),
            "without_deadline": active_tasks.filter(due_at__isnull=True).count(),
            "completion_percent": round(tasks.filter(status=TeamTask.Status.DONE).count() / tasks.exclude(status=TeamTask.Status.CANCELLED).count() * 100, 1) if tasks.exclude(status=TeamTask.Status.CANCELLED).exists() else 0,
            "estimated_minutes": tasks.aggregate(value=Sum("estimated_minutes"))["value"] or 0,
        }

        time_entries = TeamTaskTimeEntry.objects.filter(task__team=team)
        effort_summary = {
            "recorded_minutes": time_entries.aggregate(value=Sum("duration_minutes"))["value"] or 0,
            "recorded_hours": round((time_entries.aggregate(value=Sum("duration_minutes"))["value"] or 0) / 60, 2),
            "entry_count": time_entries.count(),
        }

        User = get_user_model()
        team_users = User.objects.filter(id=team.owner_id) | User.objects.filter(team_memberships__team=team)
        members = []
        for member in team_users.distinct():
            member_tasks = tasks.filter(assignee=member)
            member_entries = time_entries.filter(user=member)
            assigned = member_tasks.count()
            completed = member_tasks.filter(status=TeamTask.Status.DONE).count()
            minutes = member_entries.aggregate(value=Sum("duration_minutes"))["value"] or 0
            members.append({
                "user_id": str(member.public_id),
                "name": member.display_name,
                "assigned_tasks": assigned,
                "completed_tasks": completed,
                "open_tasks": member_tasks.exclude(status__in=[TeamTask.Status.DONE, TeamTask.Status.CANCELLED]).count(),
                "overdue_tasks": member_tasks.exclude(status__in=[TeamTask.Status.DONE, TeamTask.Status.CANCELLED]).filter(due_at__lt=now).count(),
                "recorded_minutes": minutes,
                "recorded_hours": round(minutes / 60, 2),
            })
        members.sort(key=lambda item: (-item["overdue_tasks"], -item["open_tasks"], item["name"]))

        expenses = TeamExpenseRequest.objects.filter(team=team)
        expense_totals = {}
        for currency in expenses.values_list("currency", flat=True).distinct():
            currency_expenses = expenses.filter(currency=currency)
            expense_totals[currency] = {
                "requested": currency_expenses.aggregate(value=Sum("amount"))["value"] or 0,
                "pending": currency_expenses.filter(status=TeamExpenseRequest.Status.PENDING).aggregate(value=Sum("amount"))["value"] or 0,
                "approved": currency_expenses.filter(status=TeamExpenseRequest.Status.APPROVED).aggregate(value=Sum("amount"))["value"] or 0,
                "paid_recorded": currency_expenses.filter(status=TeamExpenseRequest.Status.PAID_RECORDED).aggregate(value=Sum("amount"))["value"] or 0,
            }
        budget = getattr(team, "budget", None)
        budget_data = {"limit_amount": budget.limit_amount, "currency": budget.currency} if budget else None

        return Response({
            "team": {"public_id": str(team.public_id), "title": team.title},
            "generated_at": now,
            "tasks": task_summary,
            "effort": effort_summary,
            "members": members,
            "expenses": expense_totals,
            "budget": budget_data,
        })


from apps.notifications.models import Notification


def _notify_users(user_ids, actor, title, body, target_type="", target_id=None):
    recipient_ids = {user_id for user_id in user_ids if user_id and user_id != actor.id}
    if not recipient_ids:
        return
    Notification.objects.bulk_create([
        Notification(
            recipient_id=user_id,
            actor=actor,
            notification_type=Notification.Type.TEAM,
            title=title[:180],
            body=body[:500],
            target_type=target_type[:60],
            target_id=str(target_id or "")[:80],
        )
        for user_id in recipient_ids
    ])


def _notify_user(recipient, actor, title, body, target_type="", target_id=None):
    if recipient:
        _notify_users({recipient.id}, actor, title, body, target_type, target_id)
