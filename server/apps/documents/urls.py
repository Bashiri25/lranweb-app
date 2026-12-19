from django.urls import path
from .views import DocumentListCreateView, DocumentDetailView, DocumentGrantView, DocumentAccessListView, DocumentDownloadView

urlpatterns = [
    path("", DocumentListCreateView.as_view(), name="document-list-create"),
    path("<uuid:public_id>/download/", DocumentDownloadView.as_view(), name="document-download"),
    path("<uuid:public_id>/", DocumentDetailView.as_view(), name="document-detail"),
    path("<uuid:public_id>/access/", DocumentAccessListView.as_view(), name="document-access-list"),
    path("<uuid:public_id>/grant/", DocumentGrantView.as_view(), name="document-grant"),
]
