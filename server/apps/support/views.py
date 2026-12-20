from django.db import transaction
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.commercial.models import PlatformManagerAccount
from apps.notifications.models import Notification
from .models import SupportTicket, SupportTicketMessage
from .permissions import IsPlatformManager
from .serializers import SupportTicketSerializer, SupportTicketMessageSerializer


def _is_manager(user):
    return PlatformManagerAccount.objects.filter(user=user, is_active=True).exists()


def _notify_managers(actor, title, body, ticket):
    recipients = PlatformManagerAccount.objects.filter(is_active=True).exclude(user=actor).select_related("user")
    Notification.objects.bulk_create([Notification(recipient=item.user, actor=actor, notification_type=Notification.Type.SYSTEM, title=title, body=body[:500], target_type="support_ticket", target_id=str(ticket.public_id)) for item in recipients])


class SupportTicketListCreateView(generics.ListCreateAPIView):
    serializer_class = SupportTicketSerializer

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = SupportTicket.objects.select_related("user", "assigned_manager", "assigned_manager__user").prefetch_related("messages", "messages__sender")
        if _is_manager(self.request.user):
            status = self.request.query_params.get("status")
            kind = self.request.query_params.get("kind")
            if status:
                queryset = queryset.filter(status=status)
            if kind:
                queryset = queryset.filter(kind=kind)
            return queryset
        return queryset.filter(user=self.request.user)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["is_manager"] = _is_manager(self.request.user)
        return context

    @transaction.atomic
    def perform_create(self, serializer):
        ticket = serializer.save(user=self.request.user)
        _notify_managers(self.request.user, "درخواست جدید برای پشتیبانی", ticket.subject, ticket)


class SupportTicketDetailView(generics.RetrieveAPIView):
    serializer_class = SupportTicketSerializer
    lookup_field = "public_id"

    def get_queryset(self):
        queryset = SupportTicket.objects.select_related("user", "assigned_manager", "assigned_manager__user").prefetch_related("messages", "messages__sender")
        return queryset if _is_manager(self.request.user) else queryset.filter(user=self.request.user)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["is_manager"] = _is_manager(self.request.user)
        return context


class SupportTicketReplyView(APIView):
    def post(self, request, public_id):
        manager = _is_manager(request.user)
        ticket = SupportTicket.objects.select_related("user", "assigned_manager").filter(public_id=public_id).first()
        if not ticket or (not manager and ticket.user_id != request.user.id):
            raise NotFound("درخواست پشتیبانی پیدا نشد.")
        body = str(request.data.get("body", "")).strip()
        if not body or len(body) > 10000:
            raise ValidationError({"body": "متن پاسخ باید بین ۱ تا ۱۰۰۰۰ نویسه باشد."})
        internal = request.data.get("is_internal", False)
        if not isinstance(internal, bool):
            raise ValidationError({"is_internal": "این گزینه باید true یا false باشد."})
        if internal and not manager:
            raise PermissionDenied("یادداشت داخلی فقط برای مدیران مجاز است.")
        if ticket.status == SupportTicket.Status.CLOSED and not manager:
            raise ValidationError("این درخواست بسته شده است؛ برای ادامه، درخواست تازه‌ای ثبت کن.")
        with transaction.atomic():
            message = SupportTicketMessage.objects.create(ticket=ticket, sender=request.user, body=body, is_internal=internal)
            ticket.last_message_at = timezone.now()
            if manager and not internal:
                ticket.status = SupportTicket.Status.WAITING_USER
            elif not manager:
                ticket.status = SupportTicket.Status.IN_PROGRESS
            ticket.save(update_fields=["last_message_at", "status", "updated_at"])
            recipient = ticket.user if manager else (ticket.assigned_manager.user if ticket.assigned_manager_id else None)
            if recipient and recipient.pk != request.user.pk and not internal:
                Notification.objects.create(recipient=recipient, actor=request.user, notification_type=Notification.Type.SYSTEM, title="پاسخ جدید در درخواست پشتیبانی", body=ticket.subject[:500], target_type="support_ticket", target_id=str(ticket.public_id))
        return Response(SupportTicketMessageSerializer(message).data, status=201)


class SupportTicketManageView(APIView):
    permission_classes = [IsPlatformManager]

    def patch(self, request, public_id):
        ticket = SupportTicket.objects.filter(public_id=public_id).first()
        if not ticket:
            raise NotFound("درخواست پشتیبانی پیدا نشد.")
        status = request.data.get("status")
        if status and status not in SupportTicket.Status.values:
            raise ValidationError({"status": "وضعیت درخواست معتبر نیست."})
        priority = request.data.get("priority")
        if priority is not None:
            if priority not in SupportTicket.Priority.values:
                raise ValidationError({"priority": "اولویت درخواست معتبر نیست."})
            ticket.priority = priority
        assignee_id = request.data.get("assigned_manager")
        if assignee_id is not None:
            assignee = PlatformManagerAccount.objects.filter(public_id=assignee_id, is_active=True).first()
            if not assignee:
                raise ValidationError({"assigned_manager": "مدیر فعال پیدا نشد."})
            ticket.assigned_manager = assignee
        if status:
            ticket.status = status
            if status == SupportTicket.Status.RESOLVED:
                ticket.resolved_at = timezone.now()
            if status == SupportTicket.Status.CLOSED:
                ticket.closed_at = timezone.now()
        ticket.save(update_fields=["assigned_manager", "priority", "status", "resolved_at", "closed_at", "updated_at"])
        return Response(SupportTicketSerializer(ticket, context={"request": request, "is_manager": True}).data)
