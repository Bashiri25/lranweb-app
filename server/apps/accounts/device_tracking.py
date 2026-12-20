import uuid
from django.db import transaction
from django.utils import timezone
from apps.notifications.models import Notification
from .models import SecurityAuditEvent, UserDevice, UserSession
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
from .audit import record_security_event


def _remote_ip(request):
    # Trust the socket peer only. Do not accept spoofable X-Forwarded-For values here.
    value = request.META.get("REMOTE_ADDR")
    return value or None


@transaction.atomic
def record_login_device(request, user):
    """Record an opaque client device ID and alert only on its first appearance."""
    raw_device_id = request.headers.get("X-Device-ID", "")
    try:
        device_id = uuid.UUID(raw_device_id)
    except (ValueError, TypeError, AttributeError):
        # Older clients remain compatible; tracking starts once they send a valid UUID.
        return None

    # Lock the account row to serialize first-seen checks for this account.
    type(user).objects.select_for_update().only("pk").get(pk=user.pk)
    device_name = request.headers.get("X-Device-Name", "").strip()[:80]
    user_agent = request.META.get("HTTP_USER_AGENT", "")[:500]
    ip_address = _remote_ip(request)
    device, created = UserDevice.objects.get_or_create(
        user=user,
        device_id=device_id,
        defaults={
            "device_name": device_name,
            "user_agent": user_agent,
            "ip_address": ip_address,
            "is_active": True,
        },
    )
    if not created:
        device.device_name = device_name or device.device_name
        device.user_agent = user_agent
        device.ip_address = ip_address
        device.last_seen_at = timezone.now()
        device.is_active = True
        device.save(update_fields=[
            "device_name", "user_agent", "ip_address", "last_seen_at", "is_active",
        ])
        return device

    record_security_event(
        request,
        SecurityAuditEvent.EventType.NEW_DEVICE_LOGIN,
        user=user,
        details={
            "device_id": str(device.device_id),
            "device_name": device.device_name or "دستگاه ناشناس",
        },
    )
    Notification.objects.create(
        recipient=user,
        notification_type=Notification.Type.SYSTEM,
        title="ورود از دستگاه جدید",
        body=(
            f"ورود جدیدی از {device.device_name or 'یک دستگاه ناشناس'} ثبت شد. "
            "اگر این ورود متعلق به شما نیست، رمز عبور را تغییر دهید و نشست‌های فعال را بررسی کنید."
        )[:500],
        target_type="security_device",
        target_id=str(device.public_id),
    )
    return device


@transaction.atomic
def register_login_session(user, refresh, device=None):
    """Attach a revocable server-side session identity to a newly issued refresh token."""
    session_id = uuid.uuid4()
    refresh["session_id"] = str(session_id)
    refresh["session_version"] = user.auth_token_version
    if device is not None:
        refresh["device_id"] = str(device.device_id)
    token_string = str(refresh)
    UserSession.objects.create(user=user, device=device, session_id=session_id)
    # SimpleJWT creates OutstandingToken before custom claims are attached.
    OutstandingToken.objects.filter(jti=refresh["jti"], user=user).update(token=token_string)
    return token_string
