from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ideas.models import Idea
from apps.notifications.models import Notification
from .models import Team, TeamInvitation, TeamMembership
from .serializers import TeamSerializer, InvitationSerializer, InvitationCreateSerializer

class TeamListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Team.objects.filter(
            Q(is_open=True) | Q(owner=self.request.user) | Q(memberships__user=self.request.user)
        ).annotate(member_count=Count("memberships", distinct=True)).distinct()
    @transaction.atomic
    def perform_create(self, serializer):
        idea_id = self.request.data.get("idea")
        try: idea = Idea.objects.select_for_update().get(id=idea_id, owner=self.request.user)
        except (Idea.DoesNotExist, ValueError, TypeError): raise PermissionDenied("فقط مالک ایده می‌تواند برای آن تیم بسازد.")
        if Team.objects.filter(idea=idea).exists():
            raise ValidationError("برای این ایده قبلاً تیم ساخته شده است.")
        team = serializer.save(idea=idea, owner=self.request.user)
        TeamMembership.objects.get_or_create(
            team=team,
            user=self.request.user,
            defaults={"role": "owner"},
        )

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
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        team = Team.objects.select_for_update().get(pk=self._team().pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invited = serializer.validated_data["invited_user"]
        if invited.id == request.user.id:
            raise ValidationError("نمی‌توانی خودت را دعوت کنی.")
        existing = TeamInvitation.objects.select_for_update().filter(team=team, invited_user=invited).first()
        if existing:
            if existing.status == TeamInvitation.Status.PENDING:
                raise ValidationError("برای این کاربر دعوت‌نامه در انتظار وجود دارد.")
            existing.status = TeamInvitation.Status.PENDING
            existing.invited_by = request.user
            existing.message = serializer.validated_data.get("message", "")
            existing.responded_at = None
            existing.created_at = timezone.now()
            existing.save(update_fields=["status", "invited_by", "message", "responded_at", "created_at"])
            Notification.objects.create(
                recipient=invited,
                actor=request.user,
                notification_type=Notification.Type.TEAM,
                title=f"دعوت به تیم {team.title}"[:180],
                body=(existing.message or "برای پیوستن به یک تیم دعوت شده‌ای.")[:500],
                target_type="team_invitation",
                target_id=str(existing.public_id),
            )
            return Response(InvitationSerializer(existing).data, status=200)
        invitation = serializer.save(team=team, invited_by=request.user)
        Notification.objects.create(
            recipient=invited,
            actor=request.user,
            notification_type=Notification.Type.TEAM,
            title=f"دعوت به تیم {team.title}"[:180],
            body=(invitation.message or "برای پیوستن به یک تیم دعوت شده‌ای.")[:500],
            target_type="team_invitation",
            target_id=str(invitation.public_id),
        )
        return Response(InvitationSerializer(invitation).data, status=201)

class InvitationRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    @transaction.atomic
    def post(self, request, public_id):
        try: invitation = TeamInvitation.objects.select_for_update().select_related("team").get(public_id=public_id, invited_user=request.user)
        except TeamInvitation.DoesNotExist: raise NotFound("دعوت‌نامه پیدا نشد.")
        if invitation.status != TeamInvitation.Status.PENDING:
            raise ValidationError("این دعوت‌نامه قبلاً پاسخ داده شده است.")
        decision = request.data.get("decision")
        if decision == "accept":
            invitation.status = TeamInvitation.Status.ACCEPTED
            invitation.responded_at = timezone.now()
            invitation.save(update_fields=["status", "responded_at"])
            TeamMembership.objects.get_or_create(
                team=invitation.team,
                user=request.user,
                defaults={"role": "member"},
            )
        elif decision == "decline":
            invitation.status = TeamInvitation.Status.DECLINED
            invitation.responded_at = timezone.now()
            invitation.save(update_fields=["status", "responded_at"])
        else:
            raise ValidationError({"decision": "مقدار accept یا decline مجاز است."})
        return Response(InvitationSerializer(invitation).data)
