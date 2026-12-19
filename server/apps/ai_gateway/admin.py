from django.contrib import admin
from .models import AIProvider, AIUsage
@admin.register(AIProvider)
class AIProviderAdmin(admin.ModelAdmin):
    list_display = ("display_name", "code", "model_name", "is_enabled")
    exclude = ()
@admin.register(AIUsage)
class AIUsageAdmin(admin.ModelAdmin):
    list_display = ("user", "feature", "provider_code", "status", "created_at")
    readonly_fields = [field.name for field in AIUsage._meta.fields]
