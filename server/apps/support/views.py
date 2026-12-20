from django.db import transaction
from django.db.models import Case, When, Value, IntegerField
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
from .models import SupportTicket, SupportTicketMessage, ModerationAuditLog, ModerationAppeal
from apps.messaging.models import Conversation, Participant, Message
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
