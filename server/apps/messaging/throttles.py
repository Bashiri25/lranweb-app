from datetime import timedelta

from django.utils import timezone
from rest_framework.throttling import BaseThrottle

from .models import Message


class MessageSendThrottle(BaseThrottle):
    """محدودیت ارسال پیام بر پایه رکوردهای پایگاه داده؛ مستقل از حافظه هر پردازه."""
    rate = 10
    window = timedelta(minutes=1)

    def allow_request(self, request, view):
        self.wait_seconds = None
        if request.method != "POST":
            return True

        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return True

        now = timezone.now()
        recent = Message.objects.filter(
            sender_id=user.pk,
            created_at__gte=now - self.window,
        ).order_by("created_at")
        if recent.count() < self.rate:
            return True

        oldest = recent.values_list("created_at", flat=True).first()
        self.wait_seconds = (
            max(1, int((oldest + self.window - now).total_seconds()))
            if oldest else 60
        )
        return False

    def wait(self):
        return self.wait_seconds
