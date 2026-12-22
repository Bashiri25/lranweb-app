from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ideas.models import Idea
from apps.notifications.models import Notification
from apps.notifications.services import create_user_notification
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
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        # Serialize invitation creation for this team so concurrent requests
        # cannot create duplicate pending invitations for the same recipient.
        authorized_team = self._team()
        team = Team.objects.select_for_update().get(pk=authorized_team.pk)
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
            invitation = existing
            response_status = 200
        else:
            invitation = serializer.save(team=team, invited_by=request.user)
            response_status = 201

        create_user_notification(
            recipient=invitation.invited_user,
            actor=request.user,
            notification_type=Notification.Type.TEAM,
            title="دعوت به همکاری در یک تیم",
            body=f"برای پیوستن به تیم «{team.title}» دعوت شده‌اید.",
            target_type="team_invitation",
            target_id=invitation.public_id,
        )
        return Response(InvitationSerializer(invitation).data, status=response_status)

class InvitationRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        try:
            invitation = TeamInvitation.objects.select_for_update().select_related(
                "team", "invited_by"
            ).get(public_id=public_id, invited_user=request.user)
        except TeamInvitation.DoesNotExist:
            raise NotFound("دعوت‌نامه پیدا نشد.")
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

        decision_label = "پذیرفت" if decision == "accept" else "رد کرد"
        create_user_notification(
            recipient=invitation.invited_by,
            actor=request.user,
            notification_type=Notification.Type.TEAM,
            title="پاسخ به دعوت‌نامه تیم",
            body=f"{request.user.display_name or request.user.username} دعوت به تیم «{invitation.team.title}» را {decision_label}.",
            target_type="team_invitation",
            target_id=invitation.public_id,
        )
        return Response(InvitationSerializer(invitation).data)


class TeamMemberRemovalView(APIView):
    """Remove a team member and revoke access to the team's private conversation."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def delete(self, request, team_id, member_public_id):
        team = Team.objects.select_for_update().filter(public_id=team_id).first()
        if team is None:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != request.user.id:
            raise PermissionDenied("فقط مالک تیم می‌تواند عضو را حذف کند.")

        from django.contrib.auth import get_user_model
        from apps.messaging.models import Conversation, Participant

        member = get_user_model().objects.filter(public_id=member_public_id).first()
        if member is None or member.id == team.owner_id:
            raise NotFound("عضو تیم پیدا نشد.")

        membership = TeamMembership.objects.select_for_update().filter(
            team=team, user=member
        ).first()
        if membership is None:
            raise NotFound("عضو تیم پیدا نشد.")

        membership.delete()
        Participant.objects.filter(
            conversation__conversation_type=Conversation.ConversationType.TEAM,
            conversation__context_public_id=team.public_id,
            user=member,
            is_active=True,
        ).update(is_active=False)

        return Response({"detail": "عضویت کاربر در تیم لغو شد."}, status=200)
