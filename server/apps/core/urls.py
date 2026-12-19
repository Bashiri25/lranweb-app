from django.urls import path
from .views import HealthCheckView, GlobalSearchView

urlpatterns = [
    path("", HealthCheckView.as_view(), name="health-check"),
    path("search/", GlobalSearchView.as_view(), name="global-search"),
]
