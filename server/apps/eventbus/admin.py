from django.contrib import admin

from .models import OutboxEvent


@admin.register(OutboxEvent)
class OutboxEventAdmin(admin.ModelAdmin):
    list_display = ("event_type", "aggregate_type", "aggregate_id", "attempts", "available_at",
                    "locked_until", "processed_at", "failed_at")
    list_filter = ("event_type", "processed_at", "failed_at")
    search_fields = ("event_type", "aggregate_id", "idempotency_key")
    readonly_fields = ("public_id", "event_type", "aggregate_type", "aggregate_id",
                       "payload", "idempotency_key", "attempts", "max_attempts",
                       "available_at", "locked_until", "lease_token", "processed_at", "failed_at",
                       "last_error", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
