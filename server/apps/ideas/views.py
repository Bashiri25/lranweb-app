from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.exceptions import PermissionDenied, NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Idea, IdeaBookmark, IdeaComment, IdeaLike, IdeaStatus
from .serializers import IdeaSerializer, IdeaCommentSerializer
from .permissions import IsOwnerOrPublicReadOnly
from apps.notifications.models import Notification

class IdeaListCreateView(generics.ListCreateAPIView):
    serializer_class = IdeaSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        qs = Idea.objects.select_related("owner").annotate(
            bookmark_count=Count("bookmarks", distinct=True),
            like_count=Count("likes", distinct=True),
            comment_count=Count("comments", filter=Q(comments__is_deleted=False), distinct=True),
        )
        user = self.request.user
        if user.is_authenticated:
            qs = qs.filter(Q(status=IdeaStatus.PUBLISHED, visibility="public") | Q(owner=user))
        else:
            qs = qs.filter(status=IdeaStatus.PUBLISHED, visibility="public")
        params = self.request.query_params
        industry = params.get("industry")
        search = params.get("q")
        stage = params.get("stage")
        if industry:
            qs = qs.filter(industry__iexact=industry)
        if stage:
            qs = qs.filter(stage=stage)
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(summary__icontains=search) | Q(description__icontains=search))
        return qs

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

class IdeaDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = IdeaSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrPublicReadOnly]
    lookup_field = "public_id"

    def get_queryset(self):
        user = self.request.user
        qs = Idea.objects.select_related("owner").annotate(bookmark_count=Count("bookmarks"))
        return qs.filter(Q(status=IdeaStatus.PUBLISHED, visibility="public") | Q(owner=user))

    def perform_update(self, serializer):
        instance = serializer.save()
        if self.request.data.get("status") == IdeaStatus.PUBLISHED and not instance.published_at:
            instance.published_at = timezone.now()
            instance.save(update_fields=["published_at"])

class PublishIdeaView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        try:
            idea = Idea.objects.get(public_id=public_id, owner=request.user)
        except Idea.DoesNotExist:
            return Response({"detail": "ایده پیدا نشد."}, status=status.HTTP_404_NOT_FOUND)
        if not idea.title.strip() or not idea.summary.strip() or not idea.description.strip():
            return Response({"detail": "عنوان، خلاصه و توضیحات برای انتشار الزامی است."}, status=400)
        idea.status = IdeaStatus.PUBLISHED
        idea.published_at = timezone.now()
        idea.save(update_fields=["status", "published_at", "updated_at"])
        return Response(IdeaSerializer(idea, context={"request": request}).data)

class BookmarkIdeaView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        idea = generics.get_object_or_404(Idea, public_id=public_id, status=IdeaStatus.PUBLISHED, visibility="public")
        if idea.owner_id == request.user.id:
            raise PermissionDenied("نمی‌توانی ایده خودت را ذخیره کنی.")
        bookmark, created = IdeaBookmark.objects.get_or_create(user=request.user, idea=idea)
        if not created:
            bookmark.delete()
            return Response({"bookmarked": False})
        return Response({"bookmarked": True}, status=status.HTTP_201_CREATED)


class IdeaCommentListCreateView(generics.ListCreateAPIView):
    serializer_class = IdeaCommentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "idea_comment"

    def get_idea(self):
        idea = Idea.objects.filter(
            public_id=self.kwargs["public_id"],
            status=IdeaStatus.PUBLISHED,
            visibility="public",
        ).first()
        if not idea:
            return generics.get_object_or_404(Idea, public_id=self.kwargs["public_id"], owner=self.request.user)
        return idea

    def get_queryset(self):
        idea = self.get_idea()
        return IdeaComment.objects.filter(
            idea=idea, is_deleted=False, parent__isnull=True
        ).select_related("author").prefetch_related("replies__author")

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        items = page if page is not None else queryset
        data = []
        for comment in items:
            item = IdeaCommentSerializer(comment).data
            item["replies"] = IdeaCommentSerializer(
                comment.replies.filter(is_deleted=False).select_related("author"),
                many=True,
            ).data
            data.append(item)
        return self.get_paginated_response(data) if page is not None else Response(data)

    @transaction.atomic
    def perform_create(self, serializer):
        idea = self.get_idea()
        parent_id = self.request.data.get("parent_id")
        parent = None
        if parent_id:
            parent = IdeaComment.objects.filter(
                public_id=parent_id,
                idea=idea,
                is_deleted=False,
                parent__isnull=True,
            ).first()
            if not parent:
                raise ValidationError({"parent_id": "دیدگاه اصلی معتبر نیست."})
        comment = serializer.save(idea=idea, author=self.request.user, parent=parent)
        recipient = parent.author if parent else idea.owner
        if recipient.id != self.request.user.id:
            Notification.objects.create(
                recipient=recipient,
                actor=self.request.user,
                notification_type=Notification.Type.IDEA,
                title=f"دیدگاه جدید برای ایده {idea.title}"[:180],
                body=comment.body[:500],
                target_type="idea_comment",
                target_id=str(comment.public_id),
            )


class IdeaCommentDeleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def delete(self, request, public_id, comment_id):
        comment = IdeaComment.objects.select_for_update().filter(
            public_id=comment_id,
            idea__public_id=public_id,
            is_deleted=False,
        ).first()
        if not comment:
            raise NotFound("دیدگاه پیدا نشد.")
        if comment.author_id != request.user.id and comment.idea.owner_id != request.user.id:
            raise PermissionDenied("فقط نویسنده دیدگاه یا مالک ایده می‌تواند آن را حذف کند.")
        comment.is_deleted = True
        comment.body = ""
        comment.save(update_fields=["is_deleted", "body", "updated_at"])
        return Response({"deleted": True})


class IdeaLikeView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "idea_like"

    @transaction.atomic
    def post(self, request, public_id):
        idea = Idea.objects.select_for_update().filter(
            public_id=public_id,
            status=IdeaStatus.PUBLISHED,
            visibility="public",
        ).first()
        if not idea:
            idea = generics.get_object_or_404(Idea, public_id=public_id, owner=request.user)
        if idea.owner_id == request.user.id:
            raise PermissionDenied("نمی‌توانی ایده خودت را پسند کنی.")
        like = IdeaLike.objects.filter(idea=idea, user=request.user).first()
        if like:
            like.delete()
            return Response({"liked": False, "like_count": idea.likes.count()})
        IdeaLike.objects.create(idea=idea, user=request.user)
        Notification.objects.create(
            recipient=idea.owner,
            actor=request.user,
            notification_type=Notification.Type.IDEA,
            title=f"ایده {idea.title} پسندیده شد"[:180],
            body="یک کاربر ایده شما را پسندید.",
            target_type="idea",
            target_id=str(idea.public_id),
        )
        return Response({"liked": True, "like_count": idea.likes.count()}, status=201)
