from rest_framework.permissions import BasePermission

from .platform_controls import is_platform_admin_user


class PlatformAdminMFA(BasePermission):
    """Require a server-issued access token from the password + SMS admin flow."""
    message = "ورود دومرحله‌ای مدیریتی لازم است."

    def has_permission(self, request, view):
        auth = request.auth
        if not request.user or not request.user.is_authenticated:
            return False
        if not is_platform_admin_user(request.user):
            return False
        try:
            return auth is not None and auth.get("platform_admin_mfa") is True
        except AttributeError:
            return False
