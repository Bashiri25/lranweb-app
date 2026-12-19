from django.db.models import Q
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from .models import Team, TeamInvitation, TeamMembership
from .serializers import TeamSerializer, TeamInvitationSerializer

class TeamListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Team.objects.filter(
            Q(visibility="public") | Q(owner=self.request.user) | Q(memberships__user=self.request.user, memberships__is_active=True)
        ).distinct()
    def perform_create(self, serializer):
        idea_id = self.request.data.get("idea")
        from apps.ideas.models import Idea
        try: idea = Idea.objects.get(id=idea_id, owner=self.request.user)
        except (Idea.DoesNotExist, ValueError, TypeError): raise PermissionDenied("فقط مالک ایده می‌تواند برای آن تیم بسازد.")
        serializer.save(idea=idea, owner=self.request.user)

class TeamDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"
    def get_queryset(self):
        return Team.objects.filter(
            Q(visibility="public") | Q(owner=self.request.user) | Q(memberships__user=self.request.user, memberships__is_active=True)
        ).distinct()
    def perform_update(self, serializer):
        if self.get_object().owner_id != self.request.user.id:
            raise PermissionDenied("فقط مالک تیم می‌تواند آن را ویرایش کند.")
        serializer.save()

class TeamInvitationListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamInvitationSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        team = self._get_team()
        return TeamInvitation.objects.filter(team=team)
    def _get_team(self):
        try:
            team = Team.objects.get(public_id=self.kwargs["public_id"])
        except Team.DoesNotExist: raise NotFound("تیم پیدا نشد.")
        if team.owner_id != self.request.user.id and not TeamMembership.objects.filter(team=team, user=self.request.user, role__in=["owner","lead"], is_active=True).exists():
            raise PermissionDenied("اجازه مدیریت دعوت‌نامه‌های این تیم را نداری.")
        return team
    def perform_create(self, serializer):
        team = self._get_team()
        invited_id = self.request.data.get("invited_user")
        from django.contrib.auth import get_user_model
        User = get_user_model()
        try: invited = User.objects.get(public_id=invited_id)
        except (User.DoesNotExist, ValueError, TypeError): raise ValidationError({"invited_user":"کاربر مقصد معتبر نیست."})
        if invited.id == self.request.user.id: raise ValidationError("نمی‌توانی خودت را دعوت کنی.")
        existing = TeamInvitation.objects.filter(team=team, invited_user=invited).first()
        if existing:
            if existing.status == "pending": raise ValidationError("برای این کاربر دعوت‌نامه در انتظار وجود دارد.")
            existing.status = "pending"
            existing.invited_by = self.request.user
            existing.save(update_fields=["status","invited_by","created_at"] if hasattr(existing,"created_at") else ["status","invited_by"])
            return
        serializer.save(team=team, invited_by=self.request.user, invited_user=invited)

class TeamInvitationRespondView(generics.GenericAPIView):
    serializer_class = TeamInvitationSerializer
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try: invitation = TeamInvitation.objects.get(public_id=public_id, invited_user=request.user)
        except TeamInvitation.DoesNotExist: raise NotFound("دعوت‌نامه پیدا نشد.")
        if invitation.status != "pending": raise ValidationError("این دعوت‌نامه قبلاً پاسخ داده شده است.")
        decision = request.data.get("decision")
        if decision == "accept":
            invitation.status = "accepted"
            invitation.save(update_fields=["status"])
            TeamMembership.objects.get_or_create(team=invitation.team, user=request.user, defaults={"role":"member","is_active":True})
        elif decision == "decline":
            invitation.status = "declined"
            invitation.save(update_fields=["status"])
        else: raise ValidationError({"decision":"مقدار accept یا decline مجاز است."})
        return Response(TeamInvitationSerializer(invitation).data)
