from django.db.models import OuterRef, Subquery
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import PlatformManagerAccount, CommissionRule, SubscriptionPlan, DiscountCode, CommercialAuditLog
from .permissions import IsPlatformManager
from .serializers import PlatformManagerAccountSerializer, CommissionRuleSerializer, SubscriptionPlanSerializer, DiscountCodeSerializer


def _audit(actor, action, entity_type, entity_id, after_data, before_data=None):
    CommercialAuditLog.objects.create(
        actor=actor, action=action, entity_type=entity_type, entity_id=str(entity_id),
        before_data=before_data or {}, after_data=after_data or {},
    )


class PlatformManagerMeView(APIView):
    permission_classes = [IsPlatformManager]

    def get(self, request):
        account = PlatformManagerAccount.objects.select_related("user").get(user=request.user, is_active=True)
        others = PlatformManagerAccount.objects.filter(is_active=True).select_related("user").order_by("slot")
        return Response({"me": PlatformManagerAccountSerializer(account).data,
                         "managers": PlatformManagerAccountSerializer(others, many=True).data})


class CommissionRuleListCreateView(generics.ListCreateAPIView):
    serializer_class = CommissionRuleSerializer
    permission_classes = [IsPlatformManager]
    queryset = CommissionRule.objects.select_related("created_by").all()

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        _audit(self.request.user, "commission.created", "commission_rule", instance.public_id,
               CommissionRuleSerializer(instance).data)


class SubscriptionPlanListCreateView(generics.ListCreateAPIView):
    serializer_class = SubscriptionPlanSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsPlatformManager()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        qs = SubscriptionPlan.objects.select_related("created_by").filter(is_active=True)
        if self.request.user.is_authenticated and PlatformManagerAccount.objects.filter(user=self.request.user, is_active=True).exists():
            return SubscriptionPlan.objects.select_related("created_by").all()
        latest = SubscriptionPlan.objects.filter(
            code=OuterRef("code"), is_active=True, effective_at__lte=timezone.now()
        ).order_by("-effective_at", "-created_at").values("pk")[:1]
        return qs.filter(pk=Subquery(latest))

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        _audit(self.request.user, "subscription_plan.created", "subscription_plan", instance.public_id,
               SubscriptionPlanSerializer(instance).data)


class DiscountCodeListCreateView(generics.ListCreateAPIView):
    serializer_class = DiscountCodeSerializer
    permission_classes = [IsPlatformManager]
    queryset = DiscountCode.objects.select_related("created_by").all()

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        _audit(self.request.user, "discount_code.created", "discount_code", instance.public_id,
               DiscountCodeSerializer(instance).data)


class DiscountCodeDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = DiscountCodeSerializer
    permission_classes = [IsPlatformManager]
    lookup_field = "public_id"
    queryset = DiscountCode.objects.select_related("created_by").all()

    def perform_update(self, serializer):
        instance = self.get_object()
        before = DiscountCodeSerializer(instance).data
        updated = serializer.save()
        _audit(self.request.user, "discount_code.updated", "discount_code", updated.public_id,
               DiscountCodeSerializer(updated).data, before)


class CommercialAuditListView(generics.ListAPIView):
    permission_classes = [IsPlatformManager]
    queryset = CommercialAuditLog.objects.select_related("actor").all()

    def list(self, request, *args, **kwargs):
        rows = self.get_queryset()[:200]
        return Response([{"public_id": str(row.public_id), "actor": row.actor.display_name or row.actor.username,
                          "action": row.action, "entity_type": row.entity_type,
                          "entity_id": row.entity_id, "before": row.before_data,
                          "after": row.after_data, "created_at": row.created_at}
                         for row in rows])
