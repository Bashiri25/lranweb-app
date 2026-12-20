from django.urls import path

from .views import EnabledExtensionListView, ExtensionReviewView, ExtensionSubmissionListCreateView

urlpatterns = [
    path("", EnabledExtensionListView.as_view(), name="enabled-extensions"),
    path("manage/", ExtensionSubmissionListCreateView.as_view(), name="extension-manage"),
    path("<uuid:public_id>/review/", ExtensionReviewView.as_view(), name="extension-review"),
]
