from django.urls import path

from .views import (
    CalendarEventDetailView,
    CalendarEventInviteView,
    CalendarEventListCreateView,
    CalendarEventParticipantsView,
    CalendarEventRespondView,
    MeetingMinutesView,
)

urlpatterns = [
    path("events/", CalendarEventListCreateView.as_view(), name="calendar-event-list"),
    path("events/<uuid:public_id>/", CalendarEventDetailView.as_view(), name="calendar-event-detail"),
    path("events/<uuid:public_id>/invite/", CalendarEventInviteView.as_view(), name="calendar-event-invite"),
    path("events/<uuid:public_id>/respond/", CalendarEventRespondView.as_view(), name="calendar-event-respond"),
    path("events/<uuid:public_id>/participants/", CalendarEventParticipantsView.as_view(), name="calendar-event-participants"),
    path("events/<uuid:public_id>/minutes/", MeetingMinutesView.as_view(), name="calendar-event-minutes"),
]
