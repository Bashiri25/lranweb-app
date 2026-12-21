from django.urls import path

from .views import (
    CalendarEventDetailView,
    CalendarEventInviteView,
    CalendarEventListCreateView,
    CalendarEventParticipantsView,
    CalendarEventRespondView,
    MeetingMinutesView,
    EventResourceListCreateView,
    CalendarEventResourceView,
    MeetingActionItemStatusView,
)

urlpatterns = [
    path("events/", CalendarEventListCreateView.as_view(), name="calendar-event-list"),
    path("events/<uuid:public_id>/", CalendarEventDetailView.as_view(), name="calendar-event-detail"),
    path("events/<uuid:public_id>/invite/", CalendarEventInviteView.as_view(), name="calendar-event-invite"),
    path("events/<uuid:public_id>/respond/", CalendarEventRespondView.as_view(), name="calendar-event-respond"),
    path("events/<uuid:public_id>/participants/", CalendarEventParticipantsView.as_view(), name="calendar-event-participants"),
    path("events/<uuid:public_id>/minutes/", MeetingMinutesView.as_view(), name="calendar-event-minutes"),
    path("events/<uuid:public_id>/action-items/<int:item_id>/status/", MeetingActionItemStatusView.as_view(), name="calendar-action-item-status"),
    path("resources/", EventResourceListCreateView.as_view(), name="calendar-resource-list"),
    path("events/<uuid:public_id>/resources/", CalendarEventResourceView.as_view(), name="calendar-event-resources"),
    path("events/<uuid:public_id>/resources/<uuid:resource_public_id>/", CalendarEventResourceView.as_view(), name="calendar-event-resource-detail"),
]
