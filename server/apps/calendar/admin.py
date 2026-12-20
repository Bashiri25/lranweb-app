from django.contrib import admin

from .models import CalendarEvent, EventParticipant


class EventParticipantInline(admin.TabularInline):
    model = EventParticipant
    extra = 0
    readonly_fields = ("user", "role", "response", "invited_by", "invited_at", "responded_at")
    can_delete = False


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ("title", "organizer", "event_type", "visibility", "status", "starts_at", "ends_at")
    list_filter = ("event_type", "visibility", "status")
    search_fields = ("title", "organizer__username", "organizer__display_name")
    readonly_fields = ("public_id", "created_at", "updated_at")
    inlines = (EventParticipantInline,)


@admin.register(EventParticipant)
class EventParticipantAdmin(admin.ModelAdmin):
    list_display = ("event", "user", "role", "response", "invited_at")
    list_filter = ("role", "response")
    search_fields = ("event__title", "user__username", "user__display_name")
    readonly_fields = ("event", "user", "role", "response", "invited_by", "invited_at", "responded_at")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
