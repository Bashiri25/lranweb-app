from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ideas.models import Idea, IdeaStatus
from .models import Team, TeamInvitation, TeamMembership, TeamRole
from .serializers import TeamSerializer, InvitationCreateSerializer, InvitationSerializer

class TeamListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Team.objects.select_related("owner", "idea").annotate(member_count=Count("memberships")).filter(
            Q(is_open=True, idea__status=IdeaStatus.PUBLISHED, idea__visibility="public") |
            Q(owner=self.request.user) | Q(memberships__user=self.request.user)
        ).distinct()

    def perform_create(self, serializer):
        idea_id = self.request.data.get("idea")
        try:
            idea = Idea.objects.get(id=idea_id, owner=self.request.user)
        except (Idea.DoesNotExist, ValueError, TypeError):
            raise PermissionDenied("فقط مالک ایده می‌تواند برای آن تیم ایجاد کند.")
        with transaction.atomic():
            team = serializer.save(owner=self.request.user, idea=idea)
            TeamMembership.objects.create(team=team, user=self.request.user, role=TeamRole.OWNER)

class TeamDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"

    def get_queryset(self):
        return Team.objects.select_related("owner", "idea").annotate(member_count=Count("memberships"))

    def get_object(self):
        obj = super().get_object()
        if obj.owner_id != self.request.user.id and not obj.memberships.filter(user=self.request.user, role=TeamRole.LEAD).exists():
            if self.request.method not in permissions.SAFE_METHODS:
                raise PermissionDenied("اجازه ویرایش این تیم را نداری.")
        return obj

class TeamInvitationListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        return InvitationCreateSerializer if self.request.method == "POST" else InvitationSerializer

    def get_queryset(self):
        return TeamInvitation.objects.filter(Q(invited_user=self.request.user) | Q(invited_by=self.request.user)).select_related("team", "invited_user", "invited_by")

    def perform_create(self, serializer):
        team_id = self.kwargs["team_id"]
        try:
            team = Team.objects.get(public_id=team_id, owner=self.request.user)
        except Team.DoesNotExist:
            raise PermissionDenied("فقط مالک تیم می‌تواند دعوت‌نامه بفرستد.")
        invited_user = serializer.validated_data["invited_user"]
        if invited_user == self.request.user:
            raise PermissionDenied("نمی‌توانی خودت را دعوت کنی.")
        serializer.save(team=team, invited_by=self.request.user)

class InvitationRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        try:
            invitation = TeamInvitation.objects.select_related("team").get(public_id=public_id, invited_user=request.user)
        except TeamInvitation.DoesNotExist:
            return Response({"detail": "دعوت‌نامه پیدا نشد."}, status=404)
        if invitation.status != TeamInvitation.Status.PENDING:
            return Response({"detail": "این دعوت‌نامه قبلاً تعیین تکلیف شده است."}, status=400)
        decision = request.data.get("decision")
        if decision not in ("accept", "decline"):
            return Response({"detail": "decision باید accept یا decline باشد."}, status=400)
        with transaction.atomic():
            invitation.status = TeamInvitation.Status.ACCEPTED if decision == "accept" else TeamInvitation.Status.DECLINED
            invitation.responded_at = timezone.now()
            invitation.save(update_fields=["status", "responded_at"])
            if decision == "accept":
                TeamMembership.objects.get_or_create(team=invitation.team, user=request.user)
        return Response(InvitationSerializer(invitation).data)
