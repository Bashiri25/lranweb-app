from django.db.models import Q
from rest_framework import permissions
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.ideas.models import Idea, IdeaStatus
from apps.teams.models import Team
from apps.experts.models import ExpertProfile, ServiceListing
from apps.marketplace.models import Product
from apps.messaging.models import CommunityGroup, Conversation


class HealthCheckView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({'status': 'ok', 'service': 'ideafarin-api', 'version': '1'})


class GlobalSearchView(APIView):
    """جست‌وجوی سراسری فقط روی محتوای عمومی و قابل مشاهده."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "global_search"

    def get(self, request):
        query = (request.query_params.get("q") or "").strip()
        if len(query) < 2 or len(query) > 100:
            raise ValidationError({"q": "عبارت جست‌وجو باید بین ۲ تا ۱۰۰ نویسه باشد."})

        result_type = (request.query_params.get("type") or "all").strip().lower()
        allowed_types = {"all", "ideas", "teams", "experts", "services", "products", "groups"}
        if result_type not in allowed_types:
            raise ValidationError({"type": "نوع جست‌وجو معتبر نیست."})

        try:
            limit = int(request.query_params.get("limit", 10))
        except (TypeError, ValueError):
            raise ValidationError({"limit": "تعداد نتایج باید عدد باشد."})
        if limit < 1 or limit > 20:
            raise ValidationError({"limit": "تعداد نتایج باید بین ۱ تا ۲۰ باشد."})

        results = []

        def add(kind, public_id, title, summary, created_at, url, metadata=None):
            results.append({
                "type": kind,
                "public_id": str(public_id),
                "title": title,
                "summary": summary,
                "created_at": created_at.isoformat() if created_at else None,
                "url": url,
                "metadata": metadata or {},
            })

        if result_type in ("all", "ideas"):
            items = Idea.objects.filter(
                status=IdeaStatus.PUBLISHED, visibility="public"
            ).filter(
                Q(title__icontains=query) | Q(summary__icontains=query)
                | Q(description__icontains=query) | Q(industry__icontains=query)
            ).order_by("-created_at")[:limit]
            for item in items:
                add("idea", item.public_id, item.title, item.summary, item.created_at,
                    f"/ideas/{item.public_id}/", {"industry": item.industry, "stage": item.stage})

        if result_type in ("all", "teams"):
            items = Team.objects.filter(
                is_open=True,
                idea__status=IdeaStatus.PUBLISHED,
                idea__visibility="public",
            ).filter(
                Q(title__icontains=query) | Q(description__icontains=query)
                | Q(idea__title__icontains=query) | Q(idea__summary__icontains=query)
            ).select_related("idea").order_by("-created_at")[:limit]
            for item in items:
                add("team", item.public_id, item.title, item.description, item.created_at,
                    f"/teams/{item.public_id}/", {"idea_title": item.idea.title,
                    "collaboration_type": item.collaboration_type})

        if result_type in ("all", "experts"):
            items = ExpertProfile.objects.filter(
                is_available=True, user__is_active=True
            ).filter(
                Q(headline__icontains=query) | Q(bio__icontains=query)
                | Q(city__icontains=query) | Q(user__display_name__icontains=query)
                | Q(user__username__icontains=query)
            ).select_related("user").order_by("-created_at")[:limit]
            for item in items:
                add("expert", item.public_id, item.headline, item.bio, item.created_at,
                    f"/experts/{item.public_id}/", {"display_name": item.user.display_name or item.user.username,
                    "city": item.city, "skills": item.skills})

        if result_type in ("all", "services"):
            items = ServiceListing.objects.filter(status=ServiceListing.Status.ACTIVE).filter(
                Q(title__icontains=query) | Q(description__icontains=query)
                | Q(category__icontains=query) | Q(provider__display_name__icontains=query)
            ).select_related("provider").order_by("-created_at")[:limit]
            for item in items:
                add("service", item.public_id, item.title, item.description, item.created_at,
                    f"/services/{item.public_id}/", {"category": item.category,
                    "provider_name": item.provider.display_name or item.provider.username,
                    "pricing_type": item.pricing_type, "price_amount": item.price_amount,
                    "currency": item.currency})

        if result_type in ("all", "products"):
            items = Product.objects.filter(
                status=Product.Status.ACTIVE, seller__is_active=True, stock_quantity__gt=0
            ).filter(
                Q(title__icontains=query) | Q(description__icontains=query)
                | Q(category__icontains=query) | Q(seller__store_name__icontains=query)
            ).select_related("seller").order_by("-created_at")[:limit]
            for item in items:
                add("product", item.public_id, item.title, item.description, item.created_at,
                    f"/marketplace/products/{item.public_id}/", {"category": item.category,
                    "store_name": item.seller.store_name, "price_amount": item.price_amount,
                    "currency": item.currency})

        if result_type in ("all", "groups"):
            items = CommunityGroup.objects.filter(
                is_active=True,
                conversation__conversation_type=Conversation.ConversationType.GROUP,
            ).filter(
                Q(conversation__title__icontains=query) | Q(description__icontains=query)
                | Q(city__icontains=query)
            ).select_related("conversation").order_by("-created_at")[:limit]
            for item in items:
                add("group", item.conversation.public_id, item.conversation.title or item.get_group_type_display(),
                    item.description, item.created_at, f"/groups/{item.conversation.public_id}/",
                    {"group_type": item.group_type, "city": item.city})

        results.sort(key=lambda item: item["created_at"] or "", reverse=True)
        return Response({"query": query, "count": len(results), "results": results[:limit]})
