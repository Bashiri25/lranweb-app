from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import SecurityAuditEvent

from .models import PlatformAdminAccount
from .permissions import PlatformAdminMFA


SAFE_DETAIL_KEYS = {
    "target_type", "target_id", "total_shares", "shares",
    "recipient_user_id", "decision", "category", "priority",
}


def _safe_audit_details(details):
    """Return only allow-listed scalar values; never expose nested JSON payloads."""
    if not isinstance(details, dict):
        return {}
    safe = {}
    for key, value in details.items():
        if key not in SAFE_DETAIL_KEYS:
            continue
        if isinstance(value, bool) or value is None:
            safe[key] = value
        elif isinstance(value, (int, float)):
            safe[key] = value
        elif isinstance(value, str):
            safe[key] = value[:200]
    return safe


class PlatformSecurityAuditListView(APIView):
    """Read-only security audit feed for the two primary platform admins."""

    permission_classes = [permissions.IsAuthenticated, PlatformAdminMFA]

    def get(self, request):
        if not PlatformAdminAccount.objects.filter(
            user=request.user, is_active=True
        ).exists():
            raise PermissionDenied("فقط دو مدیر اصلی می‌توانند گزارش امنیتی پلتفرم را مشاهده کنند.")

        params = request.query_params
        allowed_params = {"limit", "offset", "event_type", "actor_id", "success"}
        unknown = set(params.keys()) - allowed_params
        if unknown:
            raise ValidationError({"query": "پارامتر فیلتر پشتیبانی نمی‌شود."})

        try:
            limit = int(params.get("limit", 50))
            offset = int(params.get("offset", 0))
        except (TypeError, ValueError):
            raise ValidationError({"pagination": "limit و offset باید عدد صحیح باشند."})
        if limit < 1 or limit > 100 or offset < 0:
            raise ValidationError({"pagination": "limit باید بین ۱ تا ۱۰۰ و offset نامنفی باشد."})

        queryset = SecurityAuditEvent.objects.select_related("user").all()
        event_type = params.get("event_type")
        if event_type:
            valid_types = {value for value, _ in SecurityAuditEvent.EventType.choices}
            if event_type not in valid_types:
                raise ValidationError({"event_type": "نوع رویداد معتبر نیست."})
            queryset = queryset.filter(event_type=event_type)

        actor_id = params.get("actor_id")
        if actor_id:
            try:
                actor_id = int(actor_id)
            except (TypeError, ValueError):
                raise ValidationError({"actor_id": "شناسه مدیر باید عدد صحیح باشد."})
            if actor_id <= 0:
                raise ValidationError({"actor_id": "شناسه مدیر معتبر نیست."})
            queryset = queryset.filter(user_id=actor_id)

        success = params.get("success")
        if success is not None:
            if success not in {"true", "false"}:
                raise ValidationError({"success": "مقدار success باید true یا false باشد."})
            queryset = queryset.filter(success=(success == "true"))

        total = queryset.count()
        events = queryset.order_by("-created_at", "-pk")[offset:offset + limit]
        results = []
        for event in events:
            results.append({
                "public_id": str(event.public_id),
                "actor": ({
                    "id": event.user_id,
                    "username": event.user.username,
                    "display_name": event.user.display_name,
                } if event.user_id else None),
                "event_type": event.event_type,
                "success": event.success,
                "ip_address": event.ip_address,
                "user_agent": event.user_agent,
                "details": _safe_audit_details(event.details),
                "created_at": event.created_at,
            })

        next_offset = offset + len(results)
        return Response({
            "count": total,
            "limit": limit,
            "offset": offset,
            "next_offset": next_offset if next_offset < total else None,
            "previous_offset": max(0, offset - limit) if offset else None,
            "results": results,
        })
