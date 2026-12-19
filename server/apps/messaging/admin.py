from django.contrib import admin
from .models import CommunityGroup


@admin.register(CommunityGroup)
class CommunityGroupAdmin(admin.ModelAdmin):
    list_display = ("conversation", "group_type", "city", "is_active", "created_at")
    list_filter = ("group_type", "is_active", "city", "created_at")
    search_fields = ("conversation__title", "description", "city")
    readonly_fields = ("conversation", "created_by", "created_at")
    fields = ("conversation", "created_by", "description", "group_type", "city", "is_active", "created_at")

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


# گفت‌وگوهای خصوصی، اعضا، پیام‌ها و پیوست‌ها عمداً در Django Admin
# ثبت نشده‌اند تا کارکنان پنل به محتوای خصوصی کاربران دسترسی پیش‌فرض نداشته باشند.
