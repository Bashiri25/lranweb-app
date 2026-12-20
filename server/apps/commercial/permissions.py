from rest_framework.permissions import BasePermission
from .models import PlatformManagerAccount


class IsPlatformManager(BasePermission):
    message = "فقط حساب‌های فعال و ثبت‌شده مدیر کل اجازه دسترسی مدیریتی دارند."

    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and PlatformManagerAccount.objects.filter(user=request.user, is_active=True).exists()
        )
