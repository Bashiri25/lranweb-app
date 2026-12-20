from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import permissions
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.commercial.permissions import IsPlatformManager
from .models import OutboxEvent


class OutboxOperationsView(APIView):
    """Manager-only operational overview; never exposes payloads, lease tokens or raw errors."""

    permission_classes = [IsPlatformManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"

    def get(self, request):
        params = request.query_params
        status = params.get("status", "all").strip().lower()
        allowed = {"all", "pending", "processing", "failed", "processed"}
        if status not in allowed:
            raise ValidationError({"status": "وضعیت معتبر نیست."})
        try:
            limit = int(params.get("limit", 30))
        except (TypeError, ValueError):
            raise ValidationError({"limit": "تعداد باید عدد صحیح باشد."})
        if not 1 <= limit <= 100:
            raise ValidationError({"limit": "تعداد باید بین ۱ تا ۱۰۰ باشد."})

        now = timezone.now()
        events = OutboxEvent.objects.all()
        if status == "pending":
            events = events.filter(processed_at__isnull=True, failed_at__isnull=True,
                                   available_at__lte=now).filter(
                Q(locked_until__isnull=True) | Q(locked_until__lte=now)
            )
        elif status == "processing":
            events = events.filter(processed_at__isnull=True, failed_at__isnull=True,
                                   locked_until__gt=now)
        elif status == "failed":
            events = events.filter(failed_at__isnull=False)
        elif status == "processed":
            events = events.filter(processed_at__isnull=False)

        counts = OutboxEvent.objects.aggregate(
            total=Count("pk"),
            pending=Count("pk", filter=Q(processed_at__isnull=True, failed_at__isnull=True,
                                         available_at__lte=now) & (
                Q(locked_until__isnull=True) | Q(locked_until__lte=now)
            )),
            processing=Count("pk", filter=Q(processed_at__isnull=True, failed_at__isnull=True,
                                            locked_until__gt=now)),
            failed=Count("pk", filter=Q(failed_at__isnull=False)),
            processed=Count("pk", filter=Q(processed_at__isnull=False)),
        )
        rows = events.order_by("-created_at", "-pk")[:limit]
        return Response({
            "counts": counts,
            "status_filter": status,
            "events": [{
                "public_id": str(event.public_id),
                "event_type": event.event_type,
                "aggregate_type": event.aggregate_type,
                "attempts": event.attempts,
                "max_attempts": event.max_attempts,
                "available_at": event.available_at,
                "locked_until": event.locked_until,
                "processed_at": event.processed_at,
                "failed_at": event.failed_at,
                "created_at": event.created_at,
                "has_error": bool(event.last_error),
            } for event in rows],
        })
