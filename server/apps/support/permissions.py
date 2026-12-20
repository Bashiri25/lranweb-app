from rest_framework.permissions import BasePermission
from apps.commercial.models import PlatformManagerAccount


class IsPlatformManager(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and PlatformManagerAccount.objects.filter(user=request.user, is_active=True).exists())


class IsModerationStaffOrPlatformManager(BasePermission):
    """Managers or explicitly authorized trust-and-safety staff may request sanctions."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if PlatformManagerAccount.objects.filter(user=request.user, is_active=True).exists():
            return True
        from .models import ModerationStaffAccess
        return ModerationStaffAccess.objects.filter(
            user=request.user, is_active=True, can_request_sanctions=True
        ).exists()
