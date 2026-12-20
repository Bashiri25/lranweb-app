from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .serializers import NotificationSerializer


class NotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Every query is scoped to the authenticated recipient; never accept a
        # recipient/user id from query parameters.
        queryset = Notification.objects.filter(
            recipient=self.request.user
        ).select_related("actor")

        unread_only = self.request.query_params.get("unread_only")
        if unread_only is not None:
            normalized = unread_only.strip().lower()
            if normalized not in {"true", "false"}:
                raise ValidationError({
                    "unread_only": "فقط مقادیر true یا false مجاز هستند."
                })
            if normalized == "true":
                queryset = queryset.filter(is_read=False)
        return queryset


class NotificationUnreadCountView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        count = Notification.objects.filter(
            recipient=request.user, is_read=False
        ).count()
        return Response({"unread_count": count})


class NotificationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        try:
            item = Notification.objects.get(
                public_id=public_id, recipient=request.user
            )
        except Notification.DoesNotExist:
            # Same response for missing and another user's notification.
            raise NotFound("اعلان پیدا نشد.")

        if not item.is_read:
            item.is_read = True
            item.read_at = timezone.now()
            item.save(update_fields=["is_read", "read_at"])
        return Response(NotificationSerializer(item).data)


class NotificationReadAllView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        updated_count = Notification.objects.filter(
            recipient=request.user, is_read=False
        ).update(is_read=True, read_at=timezone.now())
        return Response({
            "updated_count": updated_count,
            "detail": "اعلان‌های خوانده‌نشده به‌روزرسانی شدند.",
        })
