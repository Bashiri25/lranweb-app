from django.contrib import admin

from .models import (
    CalendarEvent, EventParticipant, EventReminderDelivery,
    MeetingMinutes, MeetingDecision, MeetingActionItem,
    EventResource, ResourceReservation,
)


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
    readonly_fields = (
        "public_id", "organizer", "title", "description", "event_type",
        "visibility", "status", "starts_at", "ends_at", "timezone_name",
        "location", "meeting_url", "capacity", "created_at", "updated_at",
    )
    inlines = (EventParticipantInline,)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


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



class MeetingDecisionInline(admin.TabularInline):
    model = MeetingDecision
    extra = 0
    readonly_fields = ("title", "details", "created_at")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class MeetingActionItemInline(admin.TabularInline):
    model = MeetingActionItem
    extra = 0
    readonly_fields = ("title", "description", "assignee", "due_at", "status", "created_at", "updated_at")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(MeetingMinutes)
class MeetingMinutesAdmin(admin.ModelAdmin):
    list_display = ("event", "status", "created_by", "updated_at", "published_at")
    list_filter = ("status",)
    search_fields = ("event__title", "summary")
    readonly_fields = (
        "event", "status", "summary", "created_by", "updated_by",
        "published_at", "created_at", "updated_at",
    )
    inlines = (MeetingDecisionInline, MeetingActionItemInline)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(EventReminderDelivery)
class EventReminderDeliveryAdmin(admin.ModelAdmin):
    list_display = ("event", "participant", "offset_minutes", "scheduled_for", "delivered_at")
    list_filter = ("offset_minutes",)
    readonly_fields = ("event", "participant", "offset_minutes", "scheduled_for", "delivered_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False



@admin.register(EventResource)
class EventResourceAdmin(admin.ModelAdmin):
    list_display = ("name", "resource_type", "location", "capacity", "is_active", "created_by")
    list_filter = ("resource_type", "is_active")
    search_fields = ("name", "location")
    readonly_fields = ("public_id", "created_by", "created_at", "updated_at")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ResourceReservation)
class ResourceReservationAdmin(admin.ModelAdmin):
    list_display = ("resource", "event", "starts_at", "ends_at", "status", "booked_by")
    list_filter = ("status", "resource__resource_type")
    search_fields = ("resource__name", "event__title")
    readonly_fields = (
        "resource", "event", "booked_by", "starts_at", "ends_at",
        "status", "created_at", "cancelled_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
