from django.db import transaction
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import Notification
from apps.accounts.audit import record_security_event
from apps.accounts.models import SecurityAuditEvent

from .models import (
    PlatformAdminAccount, PlatformEquityConfiguration, PlatformEquityHolding,
    PlatformEquityTransferRequest,
)
from .permissions import PlatformAdminMFA
from .platform_equity import (
    initialize_platform_equity,
    submit_platform_equity_transfer, decide_platform_equity_transfer,
)


class PlatformEquityOverviewView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def _require_primary(self, user):
        if not PlatformAdminAccount.objects.filter(user=user, is_active=True).exists():
            raise PermissionDenied("فقط دو مدیر اصلی می‌توانند اطلاعات سهام پلتفرم را مشاهده کنند.")

    def get(self, request):
        self._require_primary(request.user)
        configuration = PlatformEquityConfiguration.objects.filter(singleton_key="platform").first()
        if configuration is None:
            return Response({
                "initialized": False,
                "total_shares": None,
                "holdings": [],
                "pending_transfers": 0,
            })
        holdings = list(
            PlatformEquityHolding.objects.select_related("user").order_by("-shares", "user_id")
            .values("user_id", "user__username", "user__display_name", "shares", "updated_at")
        )
        return Response({
            "initialized": True,
            "total_shares": configuration.total_shares,
            "initialized_at": configuration.initialized_at,
            "holdings": holdings,
            "pending_transfers": PlatformEquityTransferRequest.objects.filter(
                status=PlatformEquityTransferRequest.Status.PENDING
            ).count(),
        })


class PlatformEquityInitializeView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    @transaction.atomic
    def post(self, request):
        if set(request.data.keys()) != {"total_shares", "first_shares", "second_shares"}:
            raise ValidationError({"shares": "فیلدهای total_shares، first_shares و second_shares الزامی هستند."})
        configuration = initialize_platform_equity(
            actor=request.user,
            total_shares=request.data.get("total_shares"),
            first_shares=request.data.get("first_shares"),
            second_shares=request.data.get("second_shares"),
        )
        record_security_event(
            request, SecurityAuditEvent.EventType.EQUITY_INITIALIZED,
            details={"target_type": "platform_equity_configuration", "target_id": configuration.pk,
                     "total_shares": configuration.total_shares},
            raise_on_error=True,
        )
        return Response({
            "initialized": True,
            "total_shares": configuration.total_shares,
            "initialized_at": configuration.initialized_at,
        }, status=status.HTTP_201_CREATED)


class PlatformEquityTransferListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def get(self, request):
        if not PlatformAdminAccount.objects.filter(user=request.user, is_active=True).exists():
            raise PermissionDenied("فقط دو مدیر اصلی می‌توانند درخواست‌های انتقال سهام را مشاهده کنند.")
        rows = [{
            "id": item.pk,
            "from_holder_id": item.from_holder_id,
            "from_holder_username": item.from_holder.username,
            "to_holder_id": item.to_holder_id,
            "to_holder_username": item.to_holder.username,
            "shares": item.shares,
            "status": item.status,
            "requested_by_id": item.requested_by_id,
            "decided_by_id": item.decided_by_id,
            "note": item.note,
            "decision_note": item.decision_note,
            "created_at": item.created_at,
            "reviewed_at": item.reviewed_at,
            "decisions": [{
                "actor_id": decision.actor_id,
                "decision": decision.decision,
                "note": decision.note,
                "created_at": decision.created_at,
            } for decision in item.decisions.all()],
        } for item in PlatformEquityTransferRequest.objects.select_related(
            "from_holder", "to_holder", "requested_by", "decided_by"
        ).prefetch_related("decisions")[:200]]
        return Response({"results": rows})

    @transaction.atomic
    def post(self, request):
        if set(request.data.keys()) - {"target_user_id", "shares", "note"} or not {"target_user_id", "shares"}.issubset(request.data.keys()):
            raise ValidationError({"detail": "فیلدهای لازم target_user_id و shares هستند؛ note اختیاری است."})
        transfer = submit_platform_equity_transfer(
            actor=request.user,
            target_user_id=request.data.get("target_user_id"),
            shares=request.data.get("shares"),
            note=request.data.get("note", ""),
        )
        record_security_event(
            request, SecurityAuditEvent.EventType.EQUITY_TRANSFER_CREATED,
            details={"target_type": "platform_equity_transfer", "target_id": transfer.pk,
                     "shares": transfer.shares, "recipient_user_id": transfer.to_holder_id},
            raise_on_error=True,
        )
        reviewer_ids = list(
            PlatformAdminAccount.objects.filter(is_active=True)
            .exclude(user_id=request.user.id).values_list("user_id", flat=True)
        )
        if reviewer_ids:
            Notification.objects.bulk_create([
                Notification(
                    recipient_id=admin_id,
                    actor=request.user,
                    notification_type=Notification.Type.SYSTEM,
                    title="درخواست انتقال سهام نیازمند بررسی",
                    body=f"درخواست انتقال {transfer.shares} سهم ثبت شده است.",
                    target_type="platform_equity_transfer",
                    target_id=str(transfer.pk),
                )
                for admin_id in reviewer_ids
            ])
        return Response({
            "id": transfer.pk,
            "status": transfer.status,
            "from_holder_id": transfer.from_holder_id,
            "to_holder_id": transfer.to_holder_id,
            "shares": transfer.shares,
            "created_at": transfer.created_at,
        }, status=status.HTTP_201_CREATED)


class PlatformEquityTransferDecisionView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    @transaction.atomic
    def post(self, request, pk):
        if set(request.data.keys()) - {"decision", "note"} or "decision" not in request.data:
            raise ValidationError({"detail": "فیلد decision الزامی و note اختیاری است."})
        transfer = decide_platform_equity_transfer(
            actor=request.user,
            request_id=pk,
            decision=request.data.get("decision"),
            note=request.data.get("note", ""),
        )
        record_security_event(
            request, SecurityAuditEvent.EventType.EQUITY_TRANSFER_DECIDED,
            details={"target_type": "platform_equity_transfer", "target_id": transfer.pk,
                     "shares": transfer.shares, "decision": transfer.status},
            raise_on_error=True,
        )
        decision_label = "تأیید شد" if transfer.status == PlatformEquityTransferRequest.Status.APPROVED else "رد شد"
        Notification.objects.create(
            recipient_id=transfer.requested_by_id,
            actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="نتیجه درخواست انتقال سهام",
            body=f"درخواست انتقال {transfer.shares} سهم {decision_label}.",
            target_type="platform_equity_transfer",
            target_id=str(transfer.pk),
        )
        return Response({
            "id": transfer.pk,
            "status": transfer.status,
            "decided_by_id": transfer.decided_by_id,
            "reviewed_at": transfer.reviewed_at,
        })
