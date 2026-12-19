from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ideas.models import Idea, IdeaStatus
from .models import Team, TeamInvitation, TeamMembership, TeamRole
from .serializers import TeamSerializer, InvitationSerializer, InvitationCreateSerializer

class TeamListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    def get_queryset(self):
        qs = Team.objects.all()
        public_team = Q(
            is_open=True,
            idea__status=IdeaStatus.PUBLISHED,
            idea__visibility="public",
        )
        if self.request.user.is_authenticated:
            qs = qs.filter(
                public_team | Q(owner=self.request.user) | Q(memberships__user=self.request.user)
            )
        else:
            qs = qs.filter(public_team)
        return qs.annotate(member_count=Count("memberships", distinct=True)).distinct()
    def perform_create(self, serializer):
        idea_id = self.request.data.get("idea")
        try: idea = Idea.objects.get(id=idea_id, owner=self.request.user)
        except (Idea.DoesNotExist, ValueError, TypeError): raise PermissionDenied("فقط مالک ایده می‌تواند برای آن تیم بسازد.")
        if Team.objects.filter(idea=idea).exists():
            raise ValidationError("برای این ایده قبلاً تیم ساخته شده است.")
        serializer.save(idea=idea, owner=self.request.user)

class TeamDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    lookup_field = "public_id"
    def get_queryset(self):
        qs = Team.objects.all()
        public_team = Q(
            is_open=True,
            idea__status=IdeaStatus.PUBLISHED,
            idea__visibility="public",
        )
        if self.request.user.is_authenticated:
            qs = qs.filter(
                public_team | Q(owner=self.request.user) | Q(memberships__user=self.request.user)
            )
        else:
            qs = qs.filter(public_team)
        return qs.annotate(member_count=Count("memberships", distinct=True)).distinct()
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


class TeamMemberRemoveView(APIView):
    """حذف عضو تیم و لغو فوری دسترسی او به گفتگوی تیم."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def delete(self, request, team_id, user_id):
        from apps.messaging.models import Conversation, Participant

        try:
            team = Team.objects.select_for_update().get(public_id=team_id)
        except Team.DoesNotExist:
            raise NotFound("تیم پیدا نشد.")

        manager_role = TeamMembership.objects.filter(
            team=team, user=request.user, role__in=[TeamRole.OWNER, TeamRole.LEAD]
        ).exists()
        if team.owner_id != request.user.id and not manager_role:
            raise NotFound("تیم پیدا نشد.")

        try:
            target = TeamMembership.objects.select_for_update().select_related("user").get(
                team=team, user__public_id=user_id
            )
        except TeamMembership.DoesNotExist:
            raise NotFound("عضویت پیدا نشد.")

        if target.user_id == team.owner_id:
            raise ValidationError("مالک تیم قابل حذف نیست؛ ابتدا مالکیت را منتقل کنید.")
        if team.owner_id != request.user.id and target.role in [TeamRole.OWNER, TeamRole.LEAD]:
            raise PermissionDenied("سرپرست نمی‌تواند مالک یا سرپرست دیگر را حذف کند.")

        target_user_id = target.user_id
        target.delete()

        conversation = Conversation.objects.filter(
            conversation_type=Conversation.ConversationType.TEAM,
            context_public_id=team.public_id,
        ).first()
        if conversation:
            Participant.objects.filter(
                conversation=conversation, user_id=target_user_id
            ).update(is_active=False)

        return Response(status=204)
