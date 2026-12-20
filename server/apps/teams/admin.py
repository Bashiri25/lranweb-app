from django.contrib import admin
from .models import Team


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("title", "idea", "owner", "is_open", "collaboration_type", "created_at")
    list_filter = ("is_open", "collaboration_type", "created_at")
    search_fields = ("title", "idea__title", "owner__username")
    readonly_fields = ("public_id", "created_at", "updated_at")
    autocomplete_fields = ("idea", "owner")
    fields = ("public_id", "idea", "owner", "title", "description", "collaboration_type", "is_open", "created_at", "updated_at")

    def get_queryset(self, request):
        queryset = super().get_queryset(request).select_related("idea", "owner")
        if request.user.is_superuser:
            return queryset
        return queryset.filter(idea__visibility="public", idea__status="published")

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

# دعوت‌نامه‌ها و عضویت‌ها حاوی روابط خصوصی کاربران هستند و در پنل عمومی مدیران ثبت نمی‌شوند.
