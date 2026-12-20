from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Case, When, Value, IntegerField, Q, Count
from django.utils import timezone
from datetime import timedelta
from uuid import UUID
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.commercial.models import PlatformManagerAccount
from apps.notifications.models import Notification
from apps.accounts.models import UserConnection
from .models import (
    SupportTicket, SupportTicketMessage, ModerationAuditLog, ModerationAppeal,
    AccountSanction, AccountSanctionAppeal, AccountSanctionAuditLog, ModerationStaffAccess, ModerationStaffAuditLog,
    AccountUserReport, AccountUserReportAuditLog,
)
from apps.messaging.models import Conversation, Participant, Message
from .permissions import IsPlatformManager, IsModerationStaffOrPlatformManager
from .serializers import SupportTicketSerializer, SupportTicketMessageSerializer

UserModel = get_user_model()


def _is_manager(user):
    return PlatformManagerAccount.objects.filter(user=user, is_active=True).exists()


def _is_moderation_staff(user):
    return ModerationStaffAccess.objects.filter(
        user=user, is_active=True, can_request_sanctions=True
    ).exists()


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


class ConversationReportCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "support_report"

    @transaction.atomic
    def post(self, request):
        raw_conversation_id = request.data.get("conversation_id")
        try:
            conversation_id = UUID(str(raw_conversation_id))
        except (ValueError, TypeError, AttributeError):
            raise ValidationError({"conversation_id": "شناسه گفتگو معتبر نیست."})

        conversation = Conversation.objects.select_for_update().filter(public_id=conversation_id).first()
        if not conversation or not Participant.objects.filter(
            conversation=conversation, user=request.user, is_active=True
        ).exists():
            raise NotFound("گفتگو پیدا نشد.")

        raw_message_id = request.data.get("message_id")
        reported_message = None
        if raw_message_id:
            try:
                message_id = UUID(str(raw_message_id))
            except (ValueError, TypeError, AttributeError):
                raise ValidationError({"message_id": "شناسه پیام معتبر نیست."})
            reported_message = Message.objects.select_related("sender").filter(
                public_id=message_id, conversation=conversation
            ).first()
            if not reported_message:
                raise NotFound("پیام موردنظر در این گفتگو پیدا نشد.")
            if reported_message.sender_id == request.user.id:
                raise ValidationError({"message_id": "نمی‌توان پیام خودت را به‌عنوان تخلف دیگران گزارش کنی."})

        category = str(request.data.get("category", "other")).strip()
        allowed_categories = {
            "harassment", "spam", "scam", "threat", "privacy",
            "inappropriate", "impersonation", "other",
        }
        if category not in allowed_categories:
            raise ValidationError({"category": "دسته‌بندی گزارش معتبر نیست."})
        reason = request.data.get("reason", "")
        if not isinstance(reason, str):
            raise ValidationError({"reason": "شرح گزارش باید متن باشد."})
        reason = reason.strip()
        if len(reason) < 10 or len(reason) > 3000:
            raise ValidationError({"reason": "شرح گزارش باید بین ۱۰ تا ۳۰۰۰ نویسه باشد."})

        message_count = Message.objects.filter(conversation=conversation).count()
        snapshot_messages = list(
            Message.objects.filter(conversation=conversation)
            .select_related("sender").order_by("-created_at", "-pk")[:50]
        )
        if reported_message and all(row.pk != reported_message.pk for row in snapshot_messages):
            snapshot_messages = snapshot_messages[:49] + [reported_message]
        snapshot_messages.sort(key=lambda row: (row.created_at, row.pk))
        participant_count = Participant.objects.filter(conversation=conversation).count()
        snapshot_participants = list(
            Participant.objects.filter(conversation=conversation)
            .select_related("user").order_by("joined_at", "pk")[:100]
        )
        conversation_snapshot = {
            "captured_at": timezone.now().isoformat(),
            "message_count": message_count,
            "truncated": message_count > len(snapshot_messages),
            "participant_count": participant_count,
            "participants_truncated": participant_count > len(snapshot_participants),
            "participants": [{
                "user_id": str(row.user.public_id),
                "display_name": row.user.display_name or row.user.username,
                "joined_at": row.joined_at.isoformat(),
                "is_active": row.is_active,
            } for row in snapshot_participants],
            "messages": [{
                "public_id": str(row.public_id),
                "sender_id": str(row.sender.public_id),
                "sender_name": row.sender.display_name or row.sender.username,
                "body": row.body,
                "created_at": row.created_at.isoformat(),
                "edited_at": row.edited_at.isoformat() if row.edited_at else None,
                "deleted_at": row.deleted_at.isoformat() if row.deleted_at else None,
            } for row in snapshot_messages],
        }

        active_statuses = [
            SupportTicket.Status.OPEN, SupportTicket.Status.IN_PROGRESS,
            SupportTicket.Status.WAITING_USER,
        ]
        existing = SupportTicket.objects.select_for_update().filter(
            user=request.user, kind=SupportTicket.Kind.REPORT,
            reported_conversation=conversation, reported_message=reported_message,
            status__in=active_statuses,
        ).first()
        if existing:
            additional_information_added = False
            if reason != existing.description:
                follow_up = "توضیح تکمیلی گزارش: " + reason
                if not existing.messages.filter(sender=request.user, body=follow_up).exists():
                    SupportTicketMessage.objects.create(
                        ticket=existing, sender=request.user, body=follow_up
                    )
                    existing.last_message_at = timezone.now()
                    existing.save(update_fields=["last_message_at", "updated_at"])
                    _notify_managers(
                        request.user, "توضیح تکمیلی برای گزارش تخلف", existing.subject, existing
                    )
                    additional_information_added = True
            return Response({
                "ticket": SupportTicketSerializer(
                    existing, context={"request": request, "is_manager": False}
                ).data,
                "reused": True,
                "additional_information_added": additional_information_added,
            }, status=200)

        subject = (
            "گزارش پیام در گفتگو" if reported_message
            else "گزارش تخلف در گفتگو"
        )
        ticket = SupportTicket.objects.create(
            user=request.user,
            kind=SupportTicket.Kind.REPORT,
            subject=subject,
            description=reason,
            priority=(
                SupportTicket.Priority.URGENT
                if category == "threat" else SupportTicket.Priority.HIGH
            ),
            reported_conversation=conversation,
            reported_message=reported_message,
            reported_user=reported_message.sender if reported_message else None,
            report_category=category,
            reported_message_body_snapshot=reported_message.body if reported_message else "",
            reported_message_sender_snapshot=(
                reported_message.sender.display_name or reported_message.sender.username
                if reported_message else ""
            ),
            reported_message_created_at_snapshot=(
                reported_message.created_at if reported_message else None
            ),
            reported_conversation_snapshot=conversation_snapshot,
        )
        _notify_managers(
            request.user, "گزارش تخلف جدید برای داوری", ticket.subject, ticket
        )
        return Response({
            "ticket": SupportTicketSerializer(
                ticket, context={"request": request, "is_manager": False}
            ).data,
            "reused": False,
        }, status=201)


class ModerationCaseListView(APIView):
    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    def get(self, request):
        try:
            limit = int(request.query_params.get("limit", 50))
            offset = int(request.query_params.get("offset", 0))
        except (TypeError, ValueError):
            raise ValidationError({"pagination": "limit و offset باید عدد صحیح باشند."})
        if not 1 <= limit <= 100 or not 0 <= offset <= 10000:
            raise ValidationError({"pagination": "limit باید ۱ تا ۱۰۰ و offset باید ۰ تا ۱۰۰۰۰ باشد."})

        queryset = SupportTicket.objects.filter(
            kind=SupportTicket.Kind.REPORT
        ).select_related(
            "user", "assigned_manager", "assigned_manager__user",
            "reported_conversation", "reported_message", "reported_user", "decided_by",
        ).prefetch_related("messages", "messages__sender").annotate(
            moderation_priority_order=Case(
                When(priority=SupportTicket.Priority.URGENT, then=Value(0)),
                When(priority=SupportTicket.Priority.HIGH, then=Value(1)),
                When(priority=SupportTicket.Priority.NORMAL, then=Value(2)),
                default=Value(3),
                output_field=IntegerField(),
            )
        ).order_by("moderation_priority_order", "-last_message_at", "-pk")
        status = request.query_params.get("status")
        if status:
            if status not in SupportTicket.Status.values:
                raise ValidationError({"status": "وضعیت پرونده معتبر نیست."})
            queryset = queryset.filter(status=status)
        priority = request.query_params.get("priority")
        if priority:
            if priority not in SupportTicket.Priority.values:
                raise ValidationError({"priority": "اولویت پرونده معتبر نیست."})
            queryset = queryset.filter(priority=priority)

        total = queryset.count()
        rows = list(queryset[offset:offset + limit])
        return Response({
            "results": SupportTicketSerializer(
                rows, many=True, context={"request": request, "is_manager": True}
            ).data,
            "pagination": {
                "limit": limit, "offset": offset, "total": total,
                "has_more": offset + len(rows) < total,
            },
        })


class ModerationEvidenceView(APIView):
    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "moderation_evidence"

    def get(self, request, public_id):
        ticket = SupportTicket.objects.select_related(
            "reported_conversation", "reported_message", "reported_user"
        ).filter(public_id=public_id, kind=SupportTicket.Kind.REPORT).first()
        if not ticket:
            raise NotFound("پرونده گزارش پیدا نشد.")
        conversation = ticket.reported_conversation
        if not conversation and not ticket.reported_conversation_snapshot:
            raise NotFound("مستندات گفتگو برای این پرونده موجود نیست.")

        try:
            limit = int(request.query_params.get("limit", 50))
            offset = int(request.query_params.get("offset", 0))
        except (TypeError, ValueError):
            raise ValidationError({"pagination": "limit و offset باید عدد صحیح باشند."})
        if not 1 <= limit <= 100 or not 0 <= offset <= 10000:
            raise ValidationError({"pagination": "limit باید ۱ تا ۱۰۰ و offset باید ۰ تا ۱۰۰۰۰ باشد."})

        rows = Message.objects.filter(
            conversation_id=ticket.reported_conversation_id
        ).select_related("sender").order_by("created_at", "pk") if conversation else Message.objects.none()
        total = rows.count()
        messages = list(rows[offset:offset + limit])
        ModerationAuditLog.objects.create(
            ticket=ticket,
            actor=request.user,
            action=ModerationAuditLog.Action.EVIDENCE_VIEWED,
            conversation=conversation,
            message=ticket.reported_message,
            metadata={"limit": limit, "offset": offset, "returned": len(messages)},
        )
        return Response({
            "ticket_id": str(ticket.public_id),
            "conversation": {
                "public_id": str(conversation.public_id),
                "title": conversation.title,
                "conversation_type": conversation.conversation_type,
                "created_at": conversation.created_at,
            } if conversation else None,
            "conversation_snapshot": ticket.reported_conversation_snapshot,
            "participants": [{
                "user_id": str(row.user.public_id),
                "display_name": row.user.display_name or row.user.username,
                "joined_at": row.joined_at,
                "is_active": row.is_active,
            } for row in (
                Participant.objects.filter(conversation=conversation)
                .select_related("user").order_by("joined_at", "pk")[:200]
                if conversation else Participant.objects.none()
            )],
            "current_participant_count": (
                Participant.objects.filter(conversation=conversation).count()
                if conversation else 0
            ),
            "current_participants_truncated": (
                Participant.objects.filter(conversation=conversation).count() > 200
                if conversation else False
            ),
            "reported_message_id": (
                str(ticket.reported_message.public_id) if ticket.reported_message_id else None
            ),
            "reported_message_snapshot": {
                "body": ticket.reported_message_body_snapshot,
                "sender_name": ticket.reported_message_sender_snapshot,
                "created_at": ticket.reported_message_created_at_snapshot,
            } if ticket.reported_message_body_snapshot else None,
            "messages": [{
                "public_id": str(message.public_id),
                "sender_id": str(message.sender.public_id),
                "sender_name": message.sender.display_name or message.sender.username,
                "body": message.body,
                "created_at": message.created_at,
                "edited_at": message.edited_at,
                "deleted_at": message.deleted_at,
                "is_deleted": message.deleted_at is not None,
                "is_reported_message": message.pk == ticket.reported_message_id,
            } for message in messages],
            "pagination": {
                "limit": limit, "offset": offset, "total": total,
                "has_more": offset + len(messages) < total,
            },
        })



class ModerationAppealListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "moderation_appeal"

    def _serialize(self, appeal, manager=False):
        ticket = appeal.ticket
        result = {
            "public_id": str(appeal.public_id),
            "ticket_id": str(ticket.public_id),
            "status": appeal.status,
            "body": appeal.body,
            "created_at": appeal.created_at,
            "review_note": appeal.review_note if appeal.status != ModerationAppeal.Status.PENDING else "",
            "reviewed_at": appeal.reviewed_at,
        }
        if manager:
            result.update({
                "appellant_name": appeal.appellant.display_name or appeal.appellant.username,
                "reported_user_name": (
                    ticket.reported_user.display_name or ticket.reported_user.username
                    if ticket.reported_user_id else ""
                ),
                "original_decision": ticket.decision,
                "original_decision_note": ticket.decision_note,
                "report_category": ticket.report_category,
            })
        return result

    @transaction.atomic
    def post(self, request):
        raw_ticket_id = request.data.get("ticket_id")
        try:
            ticket_uuid = UUID(str(raw_ticket_id))
        except (ValueError, TypeError, AttributeError):
            raise ValidationError({"ticket_id": "شناسه پرونده معتبر نیست."})
        ticket = SupportTicket.objects.select_for_update().filter(
            public_id=ticket_uuid, kind=SupportTicket.Kind.REPORT,
            reported_user=request.user,
        ).first()
        if not ticket:
            raise NotFound("پرونده قابل اعتراض پیدا نشد.")
        if ticket.decision not in ("warning", "content_removed") or not ticket.decided_at:
            raise ValidationError({"ticket_id": "این پرونده رأی قابل اعتراض ندارد."})
        if timezone.now() > ticket.decided_at + timedelta(days=14):
            raise ValidationError({"ticket_id": "مهلت ۱۴ روزه ثبت اعتراض به پایان رسیده است."})
        body = request.data.get("body")
        if not isinstance(body, str) or not 20 <= len(body.strip()) <= 3000:
            raise ValidationError({"body": "شرح اعتراض باید بین ۲۰ تا ۳۰۰۰ نویسه باشد."})
        if hasattr(ticket, "appeal"):
            raise ValidationError({"ticket_id": "برای این پرونده قبلاً اعتراض ثبت شده است."})
        appeal = ModerationAppeal.objects.create(
            ticket=ticket, appellant=request.user, body=body.strip()
        )
        ModerationAuditLog.objects.create(
            ticket=ticket, actor=request.user,
            action=ModerationAuditLog.Action.APPEAL_SUBMITTED,
            conversation=ticket.reported_conversation,
            message=ticket.reported_message,
            metadata={"appeal_public_id": str(appeal.public_id)},
        )
        _notify_managers(
            request.user, "اعتراض جدید به رأی داوری", ticket.subject, ticket
        )
        return Response(self._serialize(appeal), status=201)

    def get(self, request):
        queryset = ModerationAppeal.objects.select_related(
            "ticket", "appellant", "ticket__reported_user"
        )
        manager = _is_manager(request.user)
        if manager:
            status = request.query_params.get("status", ModerationAppeal.Status.PENDING)
            if status not in ModerationAppeal.Status.values:
                raise ValidationError({"status": "وضعیت اعتراض معتبر نیست."})
            queryset = queryset.filter(status=status)
            return Response({
                "results": [
                    self._serialize(row, manager=True)
                    for row in queryset[:100]
                ]
            })

        queryset = queryset.filter(appellant=request.user)
        eligible = SupportTicket.objects.filter(
            kind=SupportTicket.Kind.REPORT,
            reported_user=request.user,
            decision__in=("warning", "content_removed"),
            decided_at__gte=timezone.now() - timedelta(days=14),
        ).exclude(appeal__isnull=False).order_by("-decided_at")[:100]
        return Response({
            "results": [self._serialize(row) for row in queryset[:100]],
            "eligible_tickets": [{
                "ticket_id": str(ticket.public_id),
                "decision": ticket.decision,
                "decision_note": ticket.decision_note,
                "decided_at": ticket.decided_at,
            } for ticket in eligible],
        })


class ModerationAppealReviewView(APIView):
    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    @transaction.atomic
    def patch(self, request, public_id):
        appeal = ModerationAppeal.objects.select_for_update().select_related(
            "ticket", "appellant", "ticket__reported_user"
        ).filter(public_id=public_id).first()
        if not appeal:
            raise NotFound("اعتراض پیدا نشد.")
        if appeal.status != ModerationAppeal.Status.PENDING:
            raise ValidationError({"status": "این اعتراض قبلاً بررسی شده است."})
        outcome = request.data.get("outcome")
        note = request.data.get("review_note")
        if outcome not in (
            ModerationAppeal.Status.CONFIRMED,
            ModerationAppeal.Status.OVERTURNED,
        ):
            raise ValidationError({"outcome": "نتیجه رسیدگی معتبر نیست."})
        if not isinstance(note, str) or not 3 <= len(note.strip()) <= 3000:
            raise ValidationError({"review_note": "توضیح رسیدگی باید بین ۳ تا ۳۰۰۰ نویسه باشد."})

        ticket = SupportTicket.objects.select_for_update().get(pk=appeal.ticket_id)
        if outcome == ModerationAppeal.Status.OVERTURNED:
            if ticket.decision == "content_removed" and ticket.reported_message_id:
                message = Message.objects.select_for_update().filter(
                    pk=ticket.reported_message_id,
                    conversation_id=ticket.reported_conversation_id,
                ).first()
                if message and message.deleted_at:
                    # Soft deletion preserves the current body; do not overwrite
                    # edits made after the original report when restoring visibility.
                    message.deleted_at = None
                    message.save(update_fields=["deleted_at"])
            ticket.decision = "no_violation"
            ticket.decision_note = "رأی قبلی پس از رسیدگی به اعتراض نقض شد: " + note.strip()
            ticket.decided_by = request.user
            ticket.decided_at = timezone.now()
            ticket.save(update_fields=[
                "decision", "decision_note", "decided_by", "decided_at", "updated_at"
            ])

        appeal.status = outcome
        appeal.reviewer = request.user
        appeal.review_note = note.strip()
        appeal.reviewed_at = timezone.now()
        appeal.save(update_fields=[
            "status", "reviewer", "review_note", "reviewed_at", "updated_at"
        ])
        ModerationAuditLog.objects.create(
            ticket=ticket, actor=request.user,
            action=ModerationAuditLog.Action.APPEAL_REVIEWED,
            conversation=ticket.reported_conversation,
            message=ticket.reported_message,
            metadata={
                "appeal_public_id": str(appeal.public_id),
                "outcome": outcome,
                "review_note": appeal.review_note,
            },
        )
        for recipient, title in (
            (appeal.appellant, "نتیجه رسیدگی به اعتراض شما"),
            (ticket.user, "اعتراض به گزارش ثبت‌شده بررسی شد"),
        ):
            if recipient.pk != request.user.pk:
                Notification.objects.create(
                    recipient=recipient, actor=request.user,
                    notification_type=Notification.Type.SYSTEM,
                    title=title, body=appeal.review_note[:500],
                    target_type="support_ticket", target_id=str(ticket.public_id),
                )
        if outcome == ModerationAppeal.Status.OVERTURNED and ticket.reported_user_id:
            Notification.objects.create(
                recipient=ticket.reported_user, actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="رأی قبلی درباره شما نقض شد",
                body=appeal.review_note[:500],
                target_type="support_ticket", target_id=str(ticket.public_id),
            )
        return Response(ModerationAppealListCreateView()._serialize(appeal, manager=True))


class SupportTicketManageView(APIView):
    permission_classes = [IsPlatformManager]

    @transaction.atomic
    def patch(self, request, public_id):
        ticket = SupportTicket.objects.select_for_update().filter(public_id=public_id).first()
        if not ticket:
            raise NotFound("درخواست پشتیبانی پیدا نشد.")
        old_status = ticket.status
        old_assigned_manager_id = ticket.assigned_manager_id
        old_decision = ticket.decision
        old_decision_note = ticket.decision_note
        decision = request.data.get("decision")
        decision_note = request.data.get("decision_note")
        if decision is not None:
            allowed_decisions = [
                "no_violation", "warning", "content_removed", "referred",
            ]
            if ticket.kind != SupportTicket.Kind.REPORT:
                raise ValidationError({"decision": "ثبت رأی فقط برای پرونده گزارش تخلف مجاز است."})
            if decision not in allowed_decisions:
                raise ValidationError({"decision": "نوع رأی معتبر نیست."})
            if not isinstance(decision_note, str) or len(decision_note.strip()) < 3 or len(decision_note) > 3000:
                raise ValidationError({"decision_note": "برای رأی، توضیح ۳ تا ۳۰۰۰ نویسه‌ای لازم است."})
            if decision == "content_removed":
                if not ticket.reported_message_id:
                    raise ValidationError({
                        "decision": "برای حذف محتوا باید گزارش به یک پیام مشخص متصل باشد."
                    })
                reported_message = Message.objects.select_for_update().filter(
                    pk=ticket.reported_message_id,
                    conversation_id=ticket.reported_conversation_id,
                ).first()
                if not reported_message:
                    raise ValidationError({
                        "decision": "پیام هدف دیگر در دسترس نیست؛ مستندات ذخیره‌شده را بررسی و رأی مناسب دیگری ثبت کن."
                    })
                if not reported_message.deleted_at:
                    reported_message.deleted_at = timezone.now()
                    reported_message.save(update_fields=["deleted_at"])
            ticket.decision = decision
            ticket.decision_note = decision_note.strip()
            ticket.decided_by = request.user
            ticket.decided_at = timezone.now()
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
            try:
                assignee_pk = int(assignee_id)
            except (TypeError, ValueError):
                raise ValidationError({"assigned_manager": "شناسه مدیر معتبر نیست."})
            assignee = PlatformManagerAccount.objects.filter(pk=assignee_pk, is_active=True).first()
            if not assignee:
                raise ValidationError({"assigned_manager": "مدیر فعال پیدا نشد."})
            ticket.assigned_manager = assignee
        if status:
            ticket.status = status
            if status == SupportTicket.Status.RESOLVED:
                ticket.resolved_at = timezone.now()
            if status == SupportTicket.Status.CLOSED:
                ticket.closed_at = timezone.now()
        ticket.save(update_fields=[
            "assigned_manager", "priority", "status", "resolved_at", "closed_at",
            "decision", "decision_note", "decided_by", "decided_at", "updated_at",
        ])
        if decision is not None:
            if ticket.user_id != request.user.id:
                Notification.objects.create(
                    recipient=ticket.user,
                    actor=request.user,
                    notification_type=Notification.Type.SYSTEM,
                    title="نتیجه بررسی گزارش شما",
                    body=ticket.decision_note[:500],
                    target_type="support_ticket",
                    target_id=str(ticket.public_id),
                )
            if decision == "warning" and ticket.reported_user_id:
                Notification.objects.create(
                    recipient=ticket.reported_user,
                    actor=request.user,
                    notification_type=Notification.Type.SYSTEM,
                    title="اخطار درباره رعایت قوانین گفتگو",
                    body=ticket.decision_note[:500],
                    target_type="support_ticket",
                    target_id=str(ticket.public_id),
                )
            ModerationAuditLog.objects.create(
                ticket=ticket, actor=request.user,
                action=ModerationAuditLog.Action.DECISION_RECORDED,
                conversation=ticket.reported_conversation,
                message=ticket.reported_message,
                metadata={
                    "previous_decision": old_decision,
                    "previous_decision_note": old_decision_note,
                    "decision": decision,
                    "decision_note": ticket.decision_note,
                },
            )
        if ticket.assigned_manager_id != old_assigned_manager_id:
            ModerationAuditLog.objects.create(
                ticket=ticket, actor=request.user,
                action=ModerationAuditLog.Action.TICKET_UPDATED,
                conversation=ticket.reported_conversation,
                message=ticket.reported_message,
                metadata={
                    "previous_assigned_manager_id": old_assigned_manager_id,
                    "assigned_manager_id": ticket.assigned_manager_id,
                },
            )
        if status and status != old_status:
            ModerationAuditLog.objects.create(
                ticket=ticket, actor=request.user,
                action=ModerationAuditLog.Action.TICKET_UPDATED,
                conversation=ticket.reported_conversation,
                message=ticket.reported_message,
                metadata={"previous_status": old_status, "status": status},
            )
        return Response(SupportTicketSerializer(ticket, context={"request": request, "is_manager": True}).data)


def _notify_sanction_managers(actor, title, body, sanction):
    recipients = PlatformManagerAccount.objects.filter(is_active=True).exclude(
        user=actor
    ).select_related("user")
    Notification.objects.bulk_create([
        Notification(
            recipient=item.user,
            actor=actor,
            notification_type=Notification.Type.SYSTEM,
            title=title,
            body=body[:500],
            target_type="account_sanction",
            target_id=str(sanction.public_id),
        )
        for item in recipients
    ])


class ModerationStaffAccessView(APIView):
    """Only platform managers can grant or revoke moderation-staff permissions."""
    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    def get(self, request):
        rows = ModerationStaffAccess.objects.select_related("user", "assigned_by").all()[:200]
        return Response({"results": [{
            "public_id": str(row.public_id),
            "user_id": str(row.user.public_id),
            "username": row.user.username,
            "display_name": row.user.display_name or row.user.username,
            "is_active": row.is_active,
            "can_request_sanctions": row.can_request_sanctions,
            "max_duration_minutes": row.max_duration_minutes,
            "assigned_by": row.assigned_by.username,
            "created_at": row.created_at,
        } for row in rows]})

    @transaction.atomic
    def post(self, request):
        raw_user_id = request.data.get("user_id")
        try:
            user_uuid = UUID(str(raw_user_id))
        except (ValueError, TypeError, AttributeError):
            raise ValidationError({"user_id": "شناسه عمومی کاربر معتبر نیست."})
        user = UserModel.objects.select_for_update().filter(public_id=user_uuid, is_active=True).first()
        if not user:
            raise NotFound("کاربر فعال پیدا نشد.")
        if user.is_superuser or PlatformManagerAccount.objects.filter(user=user, is_active=True).exists():
            raise ValidationError({"user_id": "مدیران و حساب‌های سیستمی از مسیر کارکنان رسیدگی مدیریت نمی‌شوند."})
        enabled = request.data.get("can_request_sanctions", True)
        if not isinstance(enabled, bool):
            raise ValidationError({"can_request_sanctions": "مقدار باید true یا false باشد."})
        limit = request.data.get("max_duration_minutes", 1440)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 43200:
            raise ValidationError({"max_duration_minutes": "حداکثر مدت باید بین ۱ تا ۴۳۲۰۰ دقیقه باشد."})
        access, created = ModerationStaffAccess.objects.update_or_create(
            user=user,
            defaults={
                "is_active": True, "can_request_sanctions": enabled,
                "max_duration_minutes": limit, "assigned_by": request.user,
            },
        )
        ModerationStaffAuditLog.objects.create(
            staff_user=user, actor=request.user,
            action="access_created" if created else "access_updated",
            metadata={"is_active": True, "can_request_sanctions": enabled, "max_duration_minutes": limit},
        )
        return Response({
            "user_id": str(user.public_id), "is_active": access.is_active,
            "can_request_sanctions": access.can_request_sanctions,
            "max_duration_minutes": access.max_duration_minutes, "created": created,
        }, status=201 if created else 200)


class ModerationStaffAccessDetailView(APIView):
    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    @transaction.atomic
    def delete(self, request, public_id):
        access = ModerationStaffAccess.objects.select_for_update().filter(public_id=public_id).first()
        if not access:
            raise NotFound("دسترسی کارمند رسیدگی پیدا نشد.")
        access.is_active = False
        access.can_request_sanctions = False
        access.save(update_fields=["is_active", "can_request_sanctions", "updated_at"])
        ModerationStaffAuditLog.objects.create(
            staff_user=access.user, actor=request.user, action="access_revoked",
            metadata={"public_id": str(access.public_id)},
        )
        return Response({"public_id": str(access.public_id), "is_active": False})



class AccountUserReportCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "support_report"

    @transaction.atomic
    def post(self, request):
        raw_target_id = request.data.get("target_user_id")
        try:
            target_uuid = UUID(str(raw_target_id))
        except (ValueError, TypeError, AttributeError):
            raise ValidationError({"target_user_id": "شناسه عمومی حساب معتبر نیست."})

        target = UserModel.objects.select_for_update().filter(
            public_id=target_uuid, is_active=True
        ).first()
        if target is None:
            raise NotFound("حساب فعال پیدا نشد.")
        if target.pk == request.user.pk:
            raise ValidationError({"target_user_id": "نمی‌توان حساب خودت را گزارش کنی."})

        category = request.data.get("category", AccountUserReport.Category.OTHER)
        if category not in AccountUserReport.Category.values:
            raise ValidationError({"category": "دسته‌بندی گزارش معتبر نیست."})
        reason = request.data.get("reason")
        if not isinstance(reason, str) or not 20 <= len(reason.strip()) <= 3000:
            raise ValidationError({"reason": "شرح گزارش باید بین ۲۰ تا ۳۰۰۰ نویسه باشد."})
        if AccountUserReport.objects.filter(
            reporter=request.user, target_user=target,
            status=AccountUserReport.Status.PENDING,
        ).exists():
            raise ValidationError({
                "target_user_id": "برای این حساب گزارش در حال بررسی از طرف شما وجود دارد."
            })

        report = AccountUserReport.objects.create(
            reporter=request.user, target_user=target,
            category=category, reason=reason.strip(),
        )
        AccountUserReportAuditLog.objects.create(
            report=report, actor=request.user,
            action=AccountUserReportAuditLog.Action.SUBMITTED,
            metadata={"category": category},
        )
        recipients = PlatformManagerAccount.objects.filter(
            is_active=True
        ).exclude(user=request.user).select_related("user")
        Notification.objects.bulk_create([
            Notification(
                recipient=item.user, actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="گزارش جدید درباره یک حساب کاربری",
                body="گزارش جدیدی درباره یک حساب برای بررسی ثبت شده است.",
                target_type="account_user_report",
                target_id=str(report.public_id),
            ) for item in recipients
        ])
        return Response({
            "public_id": str(report.public_id),
            "status": report.status,
            "detail": "گزارش محرمانه برای بررسی مدیران ثبت شد.",
        }, status=201)


class MyAccountUserReportsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = AccountUserReport.objects.filter(
            reporter=request.user
        ).select_related("target_user").order_by("-created_at")[:100]
        return Response({"results": [{
            "public_id": str(row.public_id),
            "target_user_id": str(row.target_user.public_id),
            "category": row.category,
            "status": row.status,
            "review_note": row.review_note,
            "created_at": row.created_at,
            "reviewed_at": row.reviewed_at,
        } for row in rows]})


class AccountUserReportModerationQueueView(APIView):
    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    def get(self, request):
        status = request.query_params.get("status", AccountUserReport.Status.PENDING)
        if status not in AccountUserReport.Status.values:
            raise ValidationError({"status": "وضعیت گزارش معتبر نیست."})
        try:
            limit = int(request.query_params.get("limit", 50))
            offset = int(request.query_params.get("offset", 0))
        except (TypeError, ValueError):
            raise ValidationError({"pagination": "limit و offset باید عدد صحیح باشند."})
        if not 1 <= limit <= 100 or not 0 <= offset <= 10000:
            raise ValidationError({"pagination": "limit باید ۱ تا ۱۰۰ و offset باید ۰ تا ۱۰۰۰۰ باشد."})

        now = timezone.now()
        queryset = AccountUserReport.objects.filter(status=status).select_related(
            "reporter", "target_user", "reviewer"
        ).annotate(
            target_pending_reports=Count(
                "target_user__account_user_reports_received",
                filter=Q(target_user__account_user_reports_received__status=AccountUserReport.Status.PENDING),
                distinct=True,
            ),
            target_confirmed_reports=Count(
                "target_user__account_user_reports_received",
                filter=Q(target_user__account_user_reports_received__status=AccountUserReport.Status.CONFIRMED),
                distinct=True,
            ),
            target_sent_connections=Count(
                "target_user__sent_connection_requests",
                filter=Q(target_user__sent_connection_requests__status=UserConnection.Status.ACCEPTED),
                distinct=True,
            ),
            target_received_connections=Count(
                "target_user__received_connection_requests",
                filter=Q(target_user__received_connection_requests__status=UserConnection.Status.ACCEPTED),
                distinct=True,
            ),
            target_visible_ratings=Count(
                "target_user__received_ratings",
                filter=Q(target_user__received_ratings__is_hidden=False),
                distinct=True,
            ),
        ).order_by("created_at", "pk")
        total = queryset.count()
        rows = list(queryset[offset:offset + limit])
        results = []
        for row in rows:
            target = row.target_user
            results.append({
                "public_id": str(row.public_id),
                "reporter": {
                    "public_id": str(row.reporter.public_id),
                    "display_name": row.reporter.display_name or row.reporter.username,
                },
                "target": {
                    "public_id": str(target.public_id),
                    "display_name": target.display_name or target.username,
                    "username": target.username,
                    "is_active": target.is_active,
                    "phone_verified": target.phone_verified,
                    "profile_complete": target.is_profile_complete,
                    "account_age_days": max(0, (now - target.created_at).days),
                },
                "category": row.category,
                "reason": row.reason,
                "status": row.status,
                "review_note": row.review_note,
                "created_at": row.created_at,
                "risk_indicators": {
                    "pending_reports_about_account": row.target_pending_reports,
                    "confirmed_reports_about_account": row.target_confirmed_reports,
                    "accepted_connections": row.target_sent_connections + row.target_received_connections,
                    "visible_peer_ratings": row.target_visible_ratings,
                    "warning": "این شاخص‌ها صرفاً سرنخ بررسی‌اند و به‌تنهایی اثبات تخلف یا جعلی‌بودن حساب نیستند.",
                },
            })
        return Response({
            "results": results,
            "pagination": {
                "limit": limit, "offset": offset, "total": total,
                "has_more": offset + len(rows) < total,
            },
        })


class AccountUserReportReviewView(APIView):
    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    @transaction.atomic
    def patch(self, request, public_id):
        report = AccountUserReport.objects.select_for_update().select_related(
            "reporter", "target_user"
        ).filter(public_id=public_id).first()
        if report is None:
            raise NotFound("گزارش حساب کاربری پیدا نشد.")
        if report.status != AccountUserReport.Status.PENDING:
            raise ValidationError({"status": "این گزارش قبلاً بررسی شده است."})
        if report.target_user_id == request.user.pk or report.reporter_id == request.user.pk:
            raise PermissionDenied("مدیر نباید گزارشی را که درباره حساب خودش یا به‌وسیله خودش ثبت شده بررسی کند.")
        outcome = request.data.get("outcome")
        if outcome not in (
            AccountUserReport.Status.CONFIRMED,
            AccountUserReport.Status.DISMISSED,
            AccountUserReport.Status.DUPLICATE,
        ):
            raise ValidationError({"outcome": "نتیجه باید confirmed، dismissed یا duplicate باشد."})
        note = request.data.get("review_note")
        if not isinstance(note, str) or not 10 <= len(note.strip()) <= 1000:
            raise ValidationError({"review_note": "دلیل تصمیم باید بین ۱۰ تا ۱۰۰۰ نویسه باشد."})

        report.status = outcome
        report.reviewer = request.user
        report.review_note = note.strip()
        report.reviewed_at = timezone.now()
        report.save(update_fields=[
            "status", "reviewer", "review_note", "reviewed_at", "updated_at"
        ])
        AccountUserReportAuditLog.objects.create(
            report=report, actor=request.user,
            action=AccountUserReportAuditLog.Action.REVIEWED,
            metadata={"outcome": outcome, "review_note": note.strip()},
        )
        Notification.objects.create(
            recipient=report.reporter, actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="نتیجه بررسی گزارش حساب",
            body=(
                "گزارش شما تأیید شد؛ در صورت نیاز مدیران از فرایند مستقل محدودسازی استفاده می‌کنند."
                if outcome == AccountUserReport.Status.CONFIRMED
                else "گزارش شما بررسی شد و نتیجه در سوابق گزارش قابل مشاهده است."
            ),
            target_type="account_user_report",
            target_id=str(report.public_id),
        )
        return Response({"public_id": str(report.public_id), "status": report.status})


class AccountSanctionListCreateView(APIView):
    """Staff may request bounded temporary restrictions; managers review every request."""
    permission_classes = [IsModerationStaffOrPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    def _serialize(self, sanction):
        return {
            "public_id": str(sanction.public_id),
            "target_user_id": str(sanction.target_user.public_id),
            "target_user_name": sanction.target_user.display_name or sanction.target_user.username,
            "source_report_id": str(sanction.source_report.public_id) if sanction.source_report_id else None,
            "kind": sanction.kind,
            "status": sanction.status,
            "reason": sanction.reason,
            "starts_at": sanction.starts_at,
            "expires_at": sanction.expires_at,
            "requested_by": sanction.requested_by.display_name or sanction.requested_by.username,
            "approved_by": (
                sanction.approved_by.display_name or sanction.approved_by.username
                if sanction.approved_by_id else None
            ),
            "created_at": sanction.created_at,
        }

    def get(self, request):
        status = request.query_params.get("status", AccountSanction.Status.PENDING)
        if status not in AccountSanction.Status.values:
            raise ValidationError({"status": "وضعیت محدودیت معتبر نیست."})
        rows = AccountSanction.objects.filter(status=status)
        if not _is_manager(request.user):
            rows = rows.filter(requested_by=request.user)
        rows = rows.select_related("target_user", "requested_by", "approved_by", "source_report")[:100]
        return Response({"results": [self._serialize(row) for row in rows]})

    @transaction.atomic
    def post(self, request):
        is_manager = _is_manager(request.user)
        staff_access = None if is_manager else ModerationStaffAccess.objects.select_for_update().filter(
            user=request.user, is_active=True, can_request_sanctions=True
        ).first()
        if not is_manager and staff_access is None:
            raise PermissionDenied("مجوز ثبت درخواست محدودسازی را ندارید.")

        target_id = request.data.get("target_user_id")
        try:
            target_uuid = UUID(str(target_id))
        except (ValueError, TypeError, AttributeError):
            raise ValidationError({"target_user_id": "شناسه عمومی کاربر معتبر نیست."})
        try:
            target_user = UserModel.objects.select_for_update().get(
                public_id=target_uuid, is_active=True
            )
        except UserModel.DoesNotExist:
            raise ValidationError({"target_user_id": "حساب فعال معتبری پیدا نشد."})
        if target_user.pk == request.user.pk or target_user.is_superuser:
            raise ValidationError({"target_user_id": "این حساب برای این فرایند قابل محدودسازی نیست."})
        if PlatformManagerAccount.objects.filter(user=target_user, is_active=True).exists():
            raise ValidationError({"target_user_id": "محدودسازی حساب مدیران باید از فرایند مستقل حاکمیت مدیران انجام شود."})
        if ModerationStaffAccess.objects.filter(user=target_user, is_active=True).exists():
            raise ValidationError({"target_user_id": "محدودسازی کارکنان رسیدگی باید از فرایند مستقل منابع انسانی انجام شود."})

        source_report = None
        raw_report_id = request.data.get("source_report_id")
        if raw_report_id:
            try:
                report_uuid = UUID(str(raw_report_id))
            except (ValueError, TypeError, AttributeError):
                raise ValidationError({"source_report_id": "شناسه گزارش معتبر نیست."})
            source_report = AccountUserReport.objects.select_for_update().filter(
                public_id=report_uuid,
                target_user=target_user,
                status=AccountUserReport.Status.CONFIRMED,
            ).first()
            if source_report is None:
                raise ValidationError({
                    "source_report_id": "فقط گزارش تأییدشده مربوط به همین حساب می‌تواند مبنای درخواست محدودیت باشد."
                })

        kind = request.data.get("kind")
        if kind not in AccountSanction.Kind.values:
            raise ValidationError({"kind": "نوع محدودیت معتبر نیست."})
        if not is_manager and kind != AccountSanction.Kind.TEMPORARY:
            raise PermissionDenied("کارکنان رسیدگی فقط می‌توانند درخواست محدودیت موقت ثبت کنند.")
        reason = request.data.get("reason")
        if not isinstance(reason, str) or not 10 <= len(reason.strip()) <= 3000:
            raise ValidationError({"reason": "دلیل محدودیت باید بین ۱۰ تا ۳۰۰۰ نویسه باشد."})

        duration_fields = ("duration_minutes", "duration_hours", "duration_days")
        supplied = [field for field in duration_fields if field in request.data and request.data.get(field) not in (None, "")]
        now = timezone.now()
        expires_at = None
        duration_minutes = None
        if kind == AccountSanction.Kind.TEMPORARY:
            if len(supplied) != 1:
                raise ValidationError({"duration": "برای محدودیت موقت دقیقاً یکی از duration_minutes، duration_hours یا duration_days را وارد کنید."})
            field = supplied[0]
            value = request.data.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValidationError({field: "مدت باید عدد صحیح مثبت باشد."})
            multiplier = {"duration_minutes": 1, "duration_hours": 60, "duration_days": 1440}[field]
            duration_minutes = value * multiplier
            if duration_minutes > 43200:
                raise ValidationError({"duration": "مدت محدودیت موقت حداکثر ۳۰ روز است."})
            if staff_access and duration_minutes > staff_access.max_duration_minutes:
                raise PermissionDenied(
                    f"حداکثر مدت مجاز برای درخواست محدودیت توسط شما {staff_access.max_duration_minutes} دقیقه است."
                )
            expires_at = now + timedelta(minutes=duration_minutes)
        elif supplied:
            raise ValidationError({"duration": "برای مسدودسازی دائمی مدت تعیین نمی‌شود."})

        existing = AccountSanction.objects.filter(
            target_user=target_user,
            status__in=[AccountSanction.Status.PENDING, AccountSanction.Status.ACTIVE],
        ).filter(
            Q(status=AccountSanction.Status.PENDING) | Q(starts_at__lte=now)
        ).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=now)
        ).exists()
        if existing:
            raise ValidationError({"target_user_id": "برای این حساب محدودیت در انتظار یا مؤثری وجود دارد."})

        sanction = AccountSanction.objects.create(
            target_user=target_user, kind=kind, reason=reason.strip(),
            starts_at=now, expires_at=expires_at, requested_by=request.user,
            source_report=source_report,
        )
        AccountSanctionAuditLog.objects.create(
            sanction=sanction, actor=request.user, action="requested",
            metadata={
                "kind": kind, "duration_minutes": duration_minutes,
                "requested_by_role": "platform_manager" if is_manager else "moderation_staff",
                "source_report_public_id": str(source_report.public_id) if source_report else None,
            },
        )
        _notify_sanction_managers(
            request.user, "درخواست محدودسازی حساب برای تأیید",
            f"درخواست محدودیت برای {target_user.display_name or target_user.username}",
            sanction,
        )
        return Response(self._serialize(sanction), status=201)


class AccountSanctionReviewView(APIView):
    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    @transaction.atomic
    def post(self, request, public_id):
        sanction = AccountSanction.objects.select_for_update().select_related(
            "target_user", "requested_by"
        ).filter(public_id=public_id).first()
        if not sanction:
            raise NotFound("درخواست محدودسازی پیدا نشد.")
        if sanction.status != AccountSanction.Status.PENDING:
            raise ValidationError({"status": "این درخواست قبلاً بررسی شده است."})
        if sanction.requested_by_id == request.user.pk:
            raise PermissionDenied("تأیید درخواست محدودسازی توسط همان مدیر ثبت‌کننده مجاز نیست.")
        decision = request.data.get("decision")
        note = request.data.get("review_note", "")
        if decision not in ("approve", "reject"):
            raise ValidationError({"decision": "تصمیم باید approve یا reject باشد."})
        if not isinstance(note, str) or len(note.strip()) > 1000:
            raise ValidationError({"review_note": "توضیح حداکثر ۱۰۰۰ نویسه است."})

        now = timezone.now()
        if decision == "approve":
            duration = sanction.expires_at - sanction.starts_at if sanction.expires_at else None
            sanction.status = AccountSanction.Status.ACTIVE
            sanction.starts_at = now
            sanction.expires_at = now + duration if duration else None
            sanction.approved_by = request.user
            sanction.approved_at = now
            action = "approved"
            Notification.objects.create(
                recipient=sanction.target_user, actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="محدودیت دسترسی حساب",
                body=(
                    (
                        f"حساب شما به‌صورت موقت محدود شد. دلیل: {sanction.reason[:350]} "
                        f"پایان محدودیت: {timezone.localtime(sanction.expires_at).strftime('%Y-%m-%d %H:%M')}."
                    )
                    if sanction.kind == AccountSanction.Kind.TEMPORARY
                    else f"حساب شما به‌صورت دائمی محدود شد. دلیل: {sanction.reason[:450]}"
                ),
                target_type="account_sanction", target_id=str(sanction.public_id),
            )
        else:
            sanction.status = AccountSanction.Status.REJECTED
            sanction.approved_by = request.user
            sanction.approved_at = now
            action = "rejected"
        sanction.save(update_fields=[
            "status", "starts_at", "expires_at", "approved_by", "approved_at", "updated_at"
        ])
        AccountSanctionAuditLog.objects.create(
            sanction=sanction, actor=request.user, action=action,
            metadata={"review_note": note.strip()},
        )
        return Response({"public_id": str(sanction.public_id), "status": sanction.status})


class AccountSanctionAppealListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "moderation_appeal"

    def get(self, request):
        if _is_manager(request.user):
            rows = AccountSanctionAppeal.objects.filter(
                status=AccountSanctionAppeal.Status.PENDING
            ).select_related("appellant", "sanction", "sanction__target_user", "sanction__requested_by")[:100]
            return Response({"results": [{
                "public_id": str(row.public_id),
                "sanction_id": str(row.sanction.public_id),
                "appellant_name": row.appellant.display_name or row.appellant.username,
                "target_user_name": row.sanction.target_user.display_name or row.sanction.target_user.username,
                "kind": row.sanction.kind,
                "reason": row.sanction.reason,
                "body": row.body,
                "created_at": row.created_at,
            } for row in rows]})
        appeals = AccountSanctionAppeal.objects.filter(
            appellant=request.user
        ).select_related("sanction")[:100]
        sanctions = AccountSanction.objects.filter(
            target_user=request.user, status=AccountSanction.Status.ACTIVE,
        ).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
        ).order_by("-approved_at")[:20]
        return Response({
            "appeals": [{
                "public_id": str(row.public_id), "status": row.status,
                "body": row.body, "review_note": row.review_note,
                "created_at": row.created_at,
            } for row in appeals],
            "active_sanctions": [{
                "public_id": str(row.public_id), "kind": row.kind,
                "reason": row.reason, "expires_at": row.expires_at,
            } for row in sanctions],
        })

    @transaction.atomic
    def post(self, request):
        raw_id = request.data.get("sanction_id")
        try:
            sanction_uuid = UUID(str(raw_id))
        except (ValueError, TypeError, AttributeError):
            raise ValidationError({"sanction_id": "شناسه محدودیت معتبر نیست."})
        sanction = AccountSanction.objects.select_for_update().filter(
            public_id=sanction_uuid, target_user=request.user,
            status=AccountSanction.Status.ACTIVE,
        ).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
        ).first()
        if not sanction:
            raise NotFound("محدودیت فعالی برای اعتراض پیدا نشد.")
        body = request.data.get("body")
        if not isinstance(body, str) or not 20 <= len(body.strip()) <= 3000:
            raise ValidationError({"body": "شرح اعتراض باید بین ۲۰ تا ۳۰۰۰ نویسه باشد."})
        if hasattr(sanction, "appeal"):
            raise ValidationError({"sanction_id": "برای این محدودیت قبلاً اعتراض ثبت شده است."})
        appeal = AccountSanctionAppeal.objects.create(
            sanction=sanction, appellant=request.user, body=body.strip()
        )
        AccountSanctionAuditLog.objects.create(
            sanction=sanction, actor=request.user, action="appeal_submitted",
            metadata={"appeal_public_id": str(appeal.public_id)},
        )
        _notify_sanction_managers(
            request.user, "اعتراض به محدودیت حساب",
            "یک کاربر به محدودیت حساب خود اعتراض کرده است.",
            sanction,
        )
        return Response({"public_id": str(appeal.public_id), "status": appeal.status}, status=201)


class AccountSanctionAppealReviewView(APIView):
    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    @transaction.atomic
    def patch(self, request, public_id):
        appeal = AccountSanctionAppeal.objects.select_for_update().select_related(
            "sanction", "appellant"
        ).filter(public_id=public_id).first()
        if not appeal:
            raise NotFound("اعتراض به محدودیت پیدا نشد.")
        if appeal.status != AccountSanctionAppeal.Status.PENDING:
            raise ValidationError({"status": "این اعتراض قبلاً بررسی شده است."})
        if appeal.sanction.approved_by_id == request.user.pk:
            raise PermissionDenied("رسیدگی به اعتراض باید توسط مدیری غیر از تأییدکننده محدودیت انجام شود.")
        outcome = request.data.get("outcome")
        note = request.data.get("review_note")
        if outcome not in (
            AccountSanctionAppeal.Status.UPHELD,
            AccountSanctionAppeal.Status.OVERTURNED,
        ):
            raise ValidationError({"outcome": "نتیجه اعتراض معتبر نیست."})
        if not isinstance(note, str) or not 3 <= len(note.strip()) <= 3000:
            raise ValidationError({"review_note": "توضیح رسیدگی باید بین ۳ تا ۳۰۰۰ نویسه باشد."})

        sanction = AccountSanction.objects.select_for_update().get(pk=appeal.sanction_id)
        if outcome == AccountSanctionAppeal.Status.OVERTURNED:
            sanction.status = AccountSanction.Status.REVOKED
            sanction.revoked_by = request.user
            sanction.revoked_at = timezone.now()
            sanction.save(update_fields=["status", "revoked_by", "revoked_at", "updated_at"])
            Notification.objects.create(
                recipient=appeal.appellant, actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="محدودیت حساب شما لغو شد",
                body=note.strip()[:500],
                target_type="account_sanction", target_id=str(sanction.public_id),
            )
        if outcome == AccountSanctionAppeal.Status.UPHELD:
            Notification.objects.create(
                recipient=appeal.appellant, actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="نتیجه رسیدگی به اعتراض محدودیت حساب",
                body=note.strip()[:500],
                target_type="account_sanction", target_id=str(sanction.public_id),
            )
        appeal.status = outcome
        appeal.reviewer = request.user
        appeal.review_note = note.strip()
        appeal.reviewed_at = timezone.now()
        appeal.save(update_fields=["status", "reviewer", "review_note", "reviewed_at", "updated_at"])
        AccountSanctionAuditLog.objects.create(
            sanction=sanction, actor=request.user, action="appeal_reviewed",
            metadata={"appeal_public_id": str(appeal.public_id), "outcome": outcome, "review_note": note.strip()},
        )
        return Response({"public_id": str(appeal.public_id), "status": appeal.status})
