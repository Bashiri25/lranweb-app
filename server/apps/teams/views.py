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
from .serializers import TeamSerializer, InvitationSerializer, InvitationCreateSerializer, TeamMemberSerializer

class TeamListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Team.objects.filter(
            Q(is_open=True) | Q(owner=self.request.user) | Q(memberships__user=self.request.user)
        ).annotate(member_count=Count("memberships", distinct=True)).distinct().order_by("-updated_at", "-pk")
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
                title=("دعوت به تیم " + team.title)[:180],
                body=(existing.message or "برای همکاری در این تیم دعوت شده‌اید.")[:500],
                target_type="team_invitation",
                target_id=str(existing.public_id),
            )
            return Response(InvitationSerializer(existing).data, status=200)
        invitation = serializer.save(team=team, invited_by=request.user)
        Notification.objects.create(
            recipient=invited,
            actor=request.user,
            notification_type=Notification.Type.TEAM,
            title=("دعوت به تیم " + team.title)[:180],
            body=(invitation.message or "برای همکاری در این تیم دعوت شده‌اید.")[:500],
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


class TeamMemberListView(generics.ListAPIView):
    serializer_class = TeamMemberSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        team = Team.objects.filter(public_id=self.kwargs["public_id"]).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        is_member = TeamMembership.objects.filter(team=team, user=self.request.user).exists()
        if not team.is_open and team.owner_id != self.request.user.id and not is_member:
            raise NotFound("تیم پیدا نشد.")
        return TeamMembership.objects.filter(team=team).select_related("user").order_by("joined_at")



class TeamMemberRoleView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def patch(self, request, public_id, user_id):
        team = Team.objects.select_for_update().filter(public_id=public_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != request.user.id:
            raise PermissionDenied("فقط مالک تیم می‌تواند نقش اعضا را تغییر دهد.")
        target = TeamMembership.objects.select_for_update().filter(
            team=team, user__public_id=user_id
        ).first()
        if not target:
            raise NotFound("عضو تیم پیدا نشد.")
        if target.user_id == team.owner_id or target.role == "owner":
            raise ValidationError("نقش مالک تیم از این مسیر قابل تغییر نیست.")
        role = request.data.get("role")
        if role not in ["lead", "member"]:
            raise ValidationError({"role": "نقش فقط می‌تواند lead یا member باشد."})
        target.role = role
        target.save(update_fields=["role"])
        return Response({
            "user_id": str(target.user.public_id),
            "role": target.role,
        })


class TeamMemberRemoveView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def delete(self, request, public_id, user_id):
        team = Team.objects.select_for_update().filter(public_id=public_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        actor_membership = TeamMembership.objects.select_for_update().filter(
            team=team, user=request.user
        ).first()
        target = TeamMembership.objects.select_for_update().filter(
            team=team, user__public_id=user_id
        ).first()
        if not target:
            raise NotFound("عضو تیم پیدا نشد.")
        if target.user_id == team.owner_id or target.role == "owner":
            raise PermissionDenied("مالک تیم را نمی‌توان حذف کرد؛ ابتدا مالکیت را منتقل کن.")
        is_owner = team.owner_id == request.user.id
        is_lead = bool(actor_membership and actor_membership.role == "lead")
        if not is_owner and not (is_lead and target.role == "member"):
            raise PermissionDenied("اجازه حذف این عضو را نداری.")
        target.delete()
        return Response({"removed": True, "user_id": str(user_id)})


class TeamLeaveView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        team = Team.objects.select_for_update().filter(public_id=public_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id == request.user.id:
            raise ValidationError("مالک تیم ابتدا باید مالکیت را به عضو دیگری منتقل کند.")
        deleted, _ = TeamMembership.objects.filter(team=team, user=request.user).delete()
        if not deleted:
            raise NotFound("عضویت تیم پیدا نشد.")
        return Response({"left": True})


class TeamOwnershipTransferView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        team = Team.objects.select_for_update().filter(public_id=public_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        if team.owner_id != request.user.id:
            raise PermissionDenied("فقط مالک فعلی تیم می‌تواند مالکیت را منتقل کند.")
        target = TeamMembership.objects.select_for_update().filter(
            team=team, user__public_id=request.data.get("user_id")
        ).select_related("user").first()
        if not target:
            raise NotFound("عضو فعال مقصد پیدا نشد.")
        if target.user_id == team.owner_id:
            raise ValidationError({"user_id": "مالک فعلی نمی‌تواند مالکیت را به خودش منتقل کند."})

        previous_owner = TeamMembership.objects.select_for_update().filter(
            team=team, user=team.owner
        ).first()
        if not previous_owner:
            previous_owner = TeamMembership.objects.create(
                team=team, user=team.owner, role="owner"
            )
        previous_owner.role = "member"
        previous_owner.save(update_fields=["role"])
        target.role = "owner"
        target.save(update_fields=["role"])
        team.owner = target.user
        team.save(update_fields=["owner", "updated_at"])
        return Response({
            "transferred": True,
            "previous_owner_id": str(previous_owner.user.public_id),
            "new_owner_id": str(target.user.public_id),
        })
