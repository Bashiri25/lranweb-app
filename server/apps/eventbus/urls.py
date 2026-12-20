from django.urls import path

from .views import OutboxOperationsView

urlpatterns = [
    path("", OutboxOperationsView.as_view(), name="outbox-operations"),
]
