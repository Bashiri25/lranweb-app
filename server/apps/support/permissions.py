from rest_framework.permissions import BasePermission
from apps.commercial.models import PlatformManagerAccount


class IsPlatformManager(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and PlatformManagerAccount.objects.filter(user=request.user, is_active=True).exists())
