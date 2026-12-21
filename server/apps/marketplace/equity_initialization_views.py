from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.audit import record_security_event
from apps.accounts.models import SecurityAuditEvent

from .models import (
    PlatformAdminAccount, PlatformEquityConfiguration,
    PlatformEquityInitializationProposal,
)
from .permissions import PlatformAdminMFA
from .equity_initialization import (
    submit_equity_initialization_proposal,
    decide_equity_initialization_proposal,
)


class PlatformEquityInitializationProposalView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def get(self, request):
        if not PlatformAdminAccount.objects.filter(user=request.user, is_active=True).exists():
            raise PermissionDenied("فقط دو مدیر اصلی می‌توانند پیشنهادهای مقداردهی سهام را مشاهده کنند.")
        rows = PlatformEquityInitializationProposal.objects.select_related(
            "requested_by", "decided_by"
        )[:100]
        return Response({
            "initialized": PlatformEquityConfiguration.objects.filter(singleton_key="platform").exists(),
            "results": [{
                "id": item.pk,
                "requested_by_id": item.requested_by_id,
                "requested_by": item.requested_by.get_username(),
                "total_shares": item.total_shares,
                "first_shares": item.first_shares,
                "second_shares": item.second_shares,
                "status": item.status,
                "note": item.note,
                "decided_by_id": item.decided_by_id,
                "decision_note": item.decision_note,
                "created_at": item.created_at,
                "decided_at": item.decided_at,
            } for item in rows],
        })

    def post(self, request):
        allowed = {"total_shares", "first_shares", "second_shares", "note"}
        if set(request.data) - allowed or not {"total_shares", "first_shares", "second_shares"}.issubset(request.data):
            raise ValidationError("فیلدهای total_shares، first_shares و second_shares الزامی هستند.")
        proposal = submit_equity_initialization_proposal(
            actor=request.user,
            total_shares=request.data["total_shares"],
            first_shares=request.data["first_shares"],
            second_shares=request.data["second_shares"],
            note=request.data.get("note", ""),
        )
        record_security_event(
            request, SecurityAuditEvent.EventType.EQUITY_INITIALIZATION_PROPOSED,
            details={"target_type": "equity_initialization_proposal", "target_id": proposal.pk,
                     "total_shares": proposal.total_shares},
        )
        return Response({"id": proposal.pk, "status": proposal.status, "created_at": proposal.created_at},
                        status=status.HTTP_201_CREATED)


class PlatformEquityInitializationDecisionView(APIView):
    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def post(self, request, pk):
        if set(request.data) - {"decision", "note"} or "decision" not in request.data:
            raise ValidationError("فیلد decision الزامی و note اختیاری است.")
        proposal = decide_equity_initialization_proposal(
            actor=request.user, proposal_id=pk,
            decision=request.data["decision"], note=request.data.get("note", ""),
        )
        record_security_event(
            request, SecurityAuditEvent.EventType.EQUITY_INITIALIZATION_DECIDED,
            details={"target_type": "equity_initialization_proposal", "target_id": proposal.pk,
                     "decision": proposal.status},
        )
        return Response({"id": proposal.pk, "status": proposal.status,
                         "decided_by_id": proposal.decided_by_id, "decided_at": proposal.decided_at})
