from django.contrib import admin
from .models import ExpertProfile, ServiceListing


@admin.register(ExpertProfile)
class ExpertProfileAdmin(admin.ModelAdmin):
    list_display = ("headline", "user", "city", "experience_years", "is_available", "verified", "created_at")
    list_filter = ("is_available", "verified", "remote_available", "city")
    search_fields = ("headline", "user__username", "user__display_name", "city")
    readonly_fields = ("public_id", "created_at", "updated_at")
    autocomplete_fields = ("user",)
    fields = ("public_id", "user", "headline", "bio", "skills", "experience_years", "city",
              "remote_available", "is_available", "verified", "created_at", "updated_at")

    def get_queryset(self, request):
        queryset = super().get_queryset(request).select_related("user")
        if request.user.is_superuser:
            return queryset
        return queryset.filter(is_available=True)


@admin.register(ServiceListing)
class ServiceListingAdmin(admin.ModelAdmin):
    list_display = ("title", "provider", "category", "pricing_type", "price_amount", "currency", "status", "created_at")
    list_filter = ("status", "category", "pricing_type", "currency")
    search_fields = ("title", "provider__username", "provider__display_name", "category")
    readonly_fields = ("public_id", "created_at", "updated_at")
    autocomplete_fields = ("provider",)
    fields = ("public_id", "provider", "title", "description", "category", "skills",
              "pricing_type", "price_amount", "currency", "status", "created_at", "updated_at")

# پیام‌های خصوصی درخواست خدمات در پنل مدیریتی ثبت نمی‌شوند.
