from django.contrib import admin
from .models import AIProvider, AIUsage

@admin.register(AIProvider)
class AIProviderAdmin(admin.ModelAdmin):
    list_display = ("display_name", "code", "model_name", "input_cost_per_million",
                    "output_cost_per_million", "is_enabled")
    list_editable = ("input_cost_per_million", "output_cost_per_million", "is_enabled")

@admin.register(AIUsage)
class AIUsageAdmin(admin.ModelAdmin):
    list_display = ("user", "feature", "provider_code", "input_tokens",
                    "output_tokens", "estimated_cost", "status", "created_at")
    readonly_fields = [field.name for field in AIUsage._meta.fields]
