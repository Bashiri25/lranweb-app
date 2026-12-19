from django.urls import path
from .views import AIRequestView
urlpatterns = [path("request/", AIRequestView.as_view(), name="ai-request")]
