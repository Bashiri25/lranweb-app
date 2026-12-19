from django.utils import timezone
from django.db.models import Q
from django.db.models import CharField
from django.db.models.functions import Cast
from rest_framework import generics, permissions
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Notification
from .serializers import NotificationSerializer


def visible_notifications(user):
    from apps.messaging.models import Conversation

    active_conversations = Conversation.objects.filter(
        participants__user=user,
        participants__is_active=True,
    )
    from apps.teams.models import Team, TeamMembership
    current_team_ids = Team.objects.filter(
        Q(owner=user) | Q(memberships__user=user)
    ).values("public_id")
    active_conversations = active_conversations.filter(
        ~Q(conversation_type=Conversation.ConversationType.TEAM)
        | Q(context_public_id__in=current_team_ids)
    )
    from apps.investments.models import InvestmentProposal
    from apps.experts.models import ServiceRequest
    valid_investment_ids = InvestmentProposal.objects.filter(
        status__in=[
            InvestmentProposal.Status.SUBMITTED,
            InvestmentProposal.Status.UNDER_REVIEW,
            InvestmentProposal.Status.ACCEPTED,
        ]
    ).filter(Q(idea__owner=user) | Q(proposer=user)).values("public_id")
    valid_service_ids = ServiceRequest.objects.filter(
        status__in=[ServiceRequest.Status.PENDING, ServiceRequest.Status.ACCEPTED]
    ).filter(Q(customer=user) | Q(listing__provider=user)).values("public_id")
    active_conversations = active_conversations.filter(
        (~Q(conversation_type=Conversation.ConversationType.INVESTMENT)
         | Q(context_public_id__in=valid_investment_ids))
        & (~Q(conversation_type=Conversation.ConversationType.SERVICE)
           | Q(context_public_id__in=valid_service_ids))
    )
    active_conversation_ids = active_conversations.annotate(
        public_id_text=Cast("public_id", output_field=CharField())
    ).values("public_id_text")
    return Notification.objects.filter(recipient=user).filter(
        ~Q(notification_type=Notification.Type.MESSAGE, target_type="conversation")
        | Q(target_id__in=active_conversation_ids)
    )


class NotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return visible_notifications(self.request.user).select_related("actor")

class NotificationUnreadCountView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        return Response({"unread_count": visible_notifications(request.user).filter(is_read=False).count()})

class NotificationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try: item = visible_notifications(request.user).get(public_id=public_id)
        except Notification.DoesNotExist: raise NotFound("اعلان پیدا نشد.")
        if not item.is_read:
            item.is_read = True
            item.read_at = timezone.now()
            item.save(update_fields=["is_read", "read_at"])
        return Response(NotificationSerializer(item).data)

class NotificationReadAllView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        visible_notifications(request.user).filter(is_read=False).update(is_read=True, read_at=timezone.now())
        return Response({"detail": "اعلان‌های خوانده‌نشده به‌روزرسانی شدند."})
