from rest_framework.permissions import BasePermission
from .models import PlatformManagerAccount


class IsPlatformManager(BasePermission):
    message = "فقط دو حساب ثبت‌شده مدیر کل اجازه مدیریت تنظیمات تجاری را دارند."

    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and PlatformManagerAccount.objects.filter(user=request.user, is_active=True).exists()
        )
