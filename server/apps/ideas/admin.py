from django.contrib import admin
from .models import Idea


@admin.register(Idea)
class IdeaAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "status", "visibility", "stage", "seeking_team", "seeking_investment", "created_at")
    list_filter = ("status", "visibility", "stage", "seeking_team", "seeking_investment", "industry")
    search_fields = ("title", "summary", "owner__username", "owner__display_name", "industry")
    readonly_fields = ("public_id", "slug", "created_at", "updated_at", "published_at")
    autocomplete_fields = ("owner",)
    fieldsets = (
        ("اطلاعات ایده", {"fields": ("public_id", "owner", "title", "slug", "summary", "description")}),
        ("بررسی و انتشار", {"fields": ("status", "visibility", "stage", "published_at")}),
        ("ویژگی‌ها", {"fields": ("problem", "solution", "target_audience", "industry", "tags", "seeking_team", "seeking_investment")}),
        ("سوابق", {"fields": ("created_at", "updated_at")}),
    )

    def get_queryset(self, request):
        queryset = super().get_queryset(request).select_related("owner")
        if request.user.is_superuser:
            return queryset
        return queryset.filter(visibility="public")

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

# نشانک‌های شخصی کاربران در پنل مدیریتی ثبت نمی‌شوند.
