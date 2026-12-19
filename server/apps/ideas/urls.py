from django.urls import path
from .views import IdeaListCreateView, IdeaDetailView, PublishIdeaView, BookmarkIdeaView

urlpatterns = [
    path("", IdeaListCreateView.as_view(), name="idea-list-create"),
    path("<uuid:public_id>/", IdeaDetailView.as_view(), name="idea-detail"),
    path("<uuid:public_id>/publish/", PublishIdeaView.as_view(), name="idea-publish"),
    path("<uuid:public_id>/bookmark/", BookmarkIdeaView.as_view(), name="idea-bookmark"),
]
