from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Idea, IdeaBookmark, IdeaStatus
from .serializers import IdeaSerializer
from .permissions import IsOwnerOrPublicReadOnly

class IdeaListCreateView(generics.ListCreateAPIView):
    serializer_class = IdeaSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        qs = Idea.objects.select_related("owner").annotate(bookmark_count=Count("bookmarks"))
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
        if params.get("seeking_team") == "true":
            qs = qs.filter(seeking_team=True)
        if params.get("seeking_investment") == "true":
            qs = qs.filter(seeking_investment=True)
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(summary__icontains=search) | Q(description__icontains=search) | Q(industry__icontains=search) | Q(problem__icontains=search) | Q(solution__icontains=search) | Q(target_audience__icontains=search))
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
