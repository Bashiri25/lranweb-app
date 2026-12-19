from django.contrib import admin
from .models import AIProvider, AIUsage


class SuperuserAIAdmin(admin.ModelAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(AIProvider)
class AIProviderAdmin(SuperuserAIAdmin):
    list_display = ("display_name", "code", "model_name", "is_enabled")
    exclude = ()


@admin.register(AIUsage)
class AIUsageAdmin(SuperuserAIAdmin):
    list_display = ("user", "feature", "provider_code", "status", "created_at")
    readonly_fields = tuple(field.name for field in AIUsage._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
