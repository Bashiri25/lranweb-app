from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import permissions
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AccountSession, PlatformAdministrator, SecurityAuditEvent

User = get_user_model()


class PlatformAdminUserDetailView(APIView):
    """Read-only user profile, session metadata and security history for founders."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        admin = PlatformAdministrator.objects.filter(
            user=request.user, is_active=True, user__is_active=True
        ).first()
        if admin is None:
            raise NotFound("صفحه پیدا نشد.")
        if not admin.profile_completed:
            raise PermissionDenied("ابتدا مشخصات اولیه حساب مدیریتی را تکمیل کنید.")

        user = User.objects.filter(public_id=public_id).exclude(
            pk__in=PlatformAdministrator.objects.values_list("user_id", flat=True)
        ).first()
        if user is None:
            raise NotFound("کاربر پیدا نشد.")

        sessions = AccountSession.objects.filter(user=user).order_by("-last_refreshed_at")[:50]
        events = SecurityAuditEvent.objects.filter(user=user).order_by("-created_at")[:50]

        return Response({
            "user": {
                "public_id": str(user.public_id),
                "username": user.username,
                "display_name": user.display_name or user.get_full_name() or user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "phone_number": user.phone_number or "",
                "phone_verified": user.phone_verified,
                "city": user.city,
                "roles": user.roles if isinstance(user.roles, list) else [],
                "profile_complete": user.is_profile_complete,
                "is_active": user.is_active,
                "joined_at": user.created_at,
                "updated_at": user.updated_at,
            },
            "sessions": [{
                "public_id": str(item.public_id),
                "ip_address": item.ip_address,
                "user_agent": item.user_agent,
                "created_at": item.created_at,
                "last_seen_at": item.last_refreshed_at,
                "expires_at": item.expires_at,
                "revoked_at": item.revoked_at,
                "is_active": item.revoked_at is None and item.expires_at > timezone.now(),
            } for item in sessions],
            "security_events": [{
                "public_id": str(item.public_id),
                "event_type": item.event_type,
                "success": item.success,
                "ip_address": item.ip_address,
                "user_agent": item.user_agent,
                "created_at": item.created_at,
            } for item in events],
            "limits": {"sessions": 50, "security_events": 50},
        })
