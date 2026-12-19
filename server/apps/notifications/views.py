from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Notification
from .serializers import NotificationSerializer

class NotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user).select_related("actor")

class NotificationUnreadCountView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        return Response({"unread_count": Notification.objects.filter(recipient=request.user, is_read=False).count()})

class NotificationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try: item = Notification.objects.get(public_id=public_id, recipient=request.user)
        except Notification.DoesNotExist: raise NotFound("اعلان پیدا نشد.")
        if not item.is_read:
            item.is_read = True
            item.read_at = timezone.now()
            item.save(update_fields=["is_read", "read_at"])
        return Response(NotificationSerializer(item).data)

class NotificationReadAllView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True, read_at=timezone.now())
        return Response({"detail": "اعلان‌های خوانده‌نشده به‌روزرسانی شدند."})
