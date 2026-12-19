from django.urls import path
from .views import NotificationListView, NotificationUnreadCountView, NotificationReadView, NotificationReadAllView

urlpatterns = [
    path("", NotificationListView.as_view(), name="notification-list"),
    path("unread-count/", NotificationUnreadCountView.as_view(), name="notification-unread-count"),
    path("read-all/", NotificationReadAllView.as_view(), name="notification-read-all"),
    path("<uuid:public_id>/read/", NotificationReadView.as_view(), name="notification-read"),
]
