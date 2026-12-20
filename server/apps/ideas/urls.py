from django.urls import path
from .views import IdeaListCreateView, IdeaDetailView, PublishIdeaView, BookmarkIdeaView, IdeaCommentListCreateView, IdeaCommentDeleteView, IdeaLikeView

urlpatterns = [
    path("", IdeaListCreateView.as_view(), name="idea-list-create"),
    path("<uuid:public_id>/", IdeaDetailView.as_view(), name="idea-detail"),
    path("<uuid:public_id>/publish/", PublishIdeaView.as_view(), name="idea-publish"),
    path("<uuid:public_id>/bookmark/", BookmarkIdeaView.as_view(), name="idea-bookmark"),
    path("<uuid:public_id>/comments/", IdeaCommentListCreateView.as_view(), name="idea-comments"),
    path("<uuid:public_id>/comments/<uuid:comment_id>/", IdeaCommentDeleteView.as_view(), name="idea-comment-delete"),
    path("<uuid:public_id>/like/", IdeaLikeView.as_view(), name="idea-like"),
]
