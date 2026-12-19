from django.urls import path
from .views import ExpertListView, MyExpertProfileView, ServiceListCreateView, ServiceDetailView, ServicePublishView, ServiceRequestListCreateView

urlpatterns = [
    path("profiles/me/", MyExpertProfileView.as_view(), name="my-expert-profile"),
    path("profiles/", ExpertListView.as_view(), name="expert-list"),
    path("services/", ServiceListCreateView.as_view(), name="service-list-create"),
    path("services/<uuid:public_id>/", ServiceDetailView.as_view(), name="service-detail"),
    path("services/<uuid:public_id>/publish/", ServicePublishView.as_view(), name="service-publish"),
    path("requests/", ServiceRequestListCreateView.as_view(), name="service-request-list-create"),
]
