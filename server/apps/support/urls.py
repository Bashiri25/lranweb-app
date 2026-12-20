from django.urls import path
from .views import SupportTicketListCreateView, SupportTicketDetailView, SupportTicketReplyView, SupportTicketManageView

urlpatterns = [
    path("tickets/", SupportTicketListCreateView.as_view(), name="support-tickets"),
    path("tickets/<uuid:public_id>/", SupportTicketDetailView.as_view(), name="support-ticket-detail"),
    path("tickets/<uuid:public_id>/reply/", SupportTicketReplyView.as_view(), name="support-ticket-reply"),
    path("tickets/<uuid:public_id>/manage/", SupportTicketManageView.as_view(), name="support-ticket-manage"),
]
