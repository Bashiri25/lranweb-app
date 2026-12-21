from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.audit import record_security_event
from apps.accounts.models import SecurityAuditEvent

from .models import (
    PlatformAdminAccount, PlatformEquityConfiguration, PlatformEquityHolding,
    PlatformEquityTransferRequest, PlatformEquityLedgerEntry,
)
from .permissions import PlatformAdminMFA
from .platform_equity import submit_platform_equity_transfer, decide_platform_equity_transfer


class PlatformEquityOverviewView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def get(self, request):
        if not PlatformAdminAccount.objects.filter(user=request.user, is_active=True).exists():
            raise PermissionDenied("فقط دو مدیر اصلی اجازه مشاهده دفتر سهام را دارند.")
        config = PlatformEquityConfiguration.objects.filter(singleton_key="platform").first()
        if config is None:
            return Response({"initialized": False, "total_shares": None, "holdings": [], "pending_transfers": 0})
        holdings = PlatformEquityHolding.objects.select_related("user").order_by("-shares", "user_id")
        return Response({
            "initialized": True,
            "total_shares": config.total_shares,
            "initialized_at": config.initialized_at,
            "holdings": [{
                "user_id": item.user_id,
                "username": item.user.get_username(),
                "display_name": item.user.display_name,
                "shares": item.shares,
                "updated_at": item.updated_at,
                "percentage": round(item.shares * 100 / config.total_shares, 4),
            } for item in holdings],
            "pending_transfers": PlatformEquityTransferRequest.objects.filter(
                status=PlatformEquityTransferRequest.Status.PENDING
            ).count(),
        })


class PlatformEquityTransferListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def get(self, request):
        if not PlatformAdminAccount.objects.filter(user=request.user, is_active=True).exists():
            raise PermissionDenied("فقط دو مدیر اصلی اجازه مشاهده درخواست‌های انتقال را دارند.")
        rows = PlatformEquityTransferRequest.objects.select_related(
            "from_holder", "to_holder", "requested_by", "decided_by"
        ).prefetch_related("decisions")[:200]
        return Response({"results": [{
            "id": item.pk,
            "from_holder_id": item.from_holder_id,
            "from_holder": item.from_holder.get_username(),
            "to_holder_id": item.to_holder_id,
            "to_holder": item.to_holder.get_username(),
            "shares": item.shares,
            "status": item.status,
            "requested_by_id": item.requested_by_id,
            "decided_by_id": item.decided_by_id,
            "note": item.note,
            "decision_note": item.decision_note,
            "created_at": item.created_at,
            "reviewed_at": item.reviewed_at,
            "decisions": [{
                "actor_id": d.actor_id, "decision": d.decision,
                "note": d.note, "created_at": d.created_at,
            } for d in item.decisions.all()],
        } for item in rows]})

    def post(self, request):
        if set(request.data) - {"target_user_id", "shares", "note"} or not {"target_user_id", "shares"}.issubset(request.data):
            raise ValidationError("فیلدهای target_user_id و shares الزامی هستند.")
        transfer = submit_platform_equity_transfer(
            actor=request.user, target_user_id=request.data["target_user_id"],
            shares=request.data["shares"], note=request.data.get("note", ""),
        )
        record_security_event(request, SecurityAuditEvent.EventType.EQUITY_TRANSFER_CREATED,
            details={"target_type": "platform_equity_transfer", "target_id": transfer.pk, "shares": transfer.shares})
        return Response({"id": transfer.pk, "status": transfer.status, "shares": transfer.shares,
                         "from_holder_id": transfer.from_holder_id, "to_holder_id": transfer.to_holder_id},
                        status=status.HTTP_201_CREATED)


class PlatformEquityTransferDecisionView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def post(self, request, pk):
        if set(request.data) - {"decision", "note"} or "decision" not in request.data:
            raise ValidationError("فیلد decision الزامی و note اختیاری است.")
        transfer = decide_platform_equity_transfer(
            actor=request.user, request_id=pk, decision=request.data["decision"],
            note=request.data.get("note", ""),
        )
        record_security_event(request, SecurityAuditEvent.EventType.EQUITY_TRANSFER_DECIDED,
            details={"target_type": "platform_equity_transfer", "target_id": transfer.pk,
                     "shares": transfer.shares, "decision": transfer.status})
        return Response({"id": transfer.pk, "status": transfer.status,
                         "decided_by_id": transfer.decided_by_id, "reviewed_at": transfer.reviewed_at})



class PlatformEquityLedgerHistoryView(APIView):
    """Read-only ledger history and balance reconciliation for the two primary admins."""
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def get(self, request):
        if not PlatformAdminAccount.objects.filter(user=request.user, is_active=True).exists():
            raise PermissionDenied("فقط دو مدیر اصلی اجازه مشاهده تاریخچه دفتر سهام را دارند.")
        config = PlatformEquityConfiguration.objects.filter(singleton_key="platform").first()
        if config is None:
            return Response({"initialized": False, "reconciled": False, "entries": []})
        entries = PlatformEquityLedgerEntry.objects.select_related(
            "holder", "actor", "transfer"
        ).order_by("-created_at", "-pk")
        holder_id = request.query_params.get("holder_id")
        if holder_id:
            try:
                holder_id = int(holder_id)
            except (TypeError, ValueError):
                raise ValidationError({"holder_id": "شناسه دارنده سهام معتبر نیست."})
            entries = entries.filter(holder_id=holder_id)
        total_balance = sum(PlatformEquityHolding.objects.values_list("shares", flat=True))
        discrepancies = []
        for holding in PlatformEquityHolding.objects.select_related("user").all():
            ledger_balance = sum(PlatformEquityLedgerEntry.objects.filter(
                holder_id=holding.user_id
            ).values_list("shares_delta", flat=True))
            if ledger_balance != holding.shares:
                discrepancies.append({
                    "holder_id": holding.user_id,
                    "ledger_balance": ledger_balance,
                    "current_balance": holding.shares,
                })
        return Response({
            "initialized": True,
            "total_shares": config.total_shares,
            "current_total": total_balance,
            "total_reconciled": total_balance == config.total_shares,
            "holder_balances_reconciled": not discrepancies,
            "reconciled": total_balance == config.total_shares and not discrepancies,
            "discrepancies": discrepancies,
            "entries": [{
                "id": item.pk,
                "holder_id": item.holder_id,
                "holder": item.holder.get_username(),
                "actor_id": item.actor_id,
                "actor": item.actor.get_username(),
                "transfer_id": item.transfer_id,
                "entry_type": item.entry_type,
                "shares_delta": item.shares_delta,
                "balance_before": item.balance_before,
                "balance_after": item.balance_after,
                "note": item.note,
                "created_at": item.created_at,
            } for item in entries[:200]],
        })
