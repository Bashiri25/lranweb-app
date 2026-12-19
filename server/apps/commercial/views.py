from django.db.models import OuterRef, Subquery
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import PlatformManagerAccount, CommissionRule, CommissionCharge, SubscriptionPlan, DiscountCode, CommercialAuditLog
from .permissions import IsPlatformManager
from .serializers import PlatformManagerAccountSerializer, CommissionRuleSerializer, CommissionChargeSerializer, SubscriptionPlanSerializer, DiscountCodeSerializer


def _audit(actor, action, entity_type, entity_id, after_data, before_data=None):
    CommercialAuditLog.objects.create(
        actor=actor, action=action, entity_type=entity_type, entity_id=str(entity_id),
        before_data=before_data or {}, after_data=after_data or {},
    )


def _notify_other_managers(actor, title, body, entity_id):
    from apps.notifications.models import Notification
    recipients = PlatformManagerAccount.objects.filter(is_active=True).exclude(user=actor).select_related("user")
    Notification.objects.bulk_create([
        Notification(
            recipient=account.user, actor=actor, notification_type=Notification.Type.SYSTEM,
            title=title[:180], body=body[:500], target_type="commercial_settings",
            target_id=str(entity_id)[:80],
        )
        for account in recipients
    ])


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

    def get_queryset(self):
        queryset = super().get_queryset()
        scope = self.request.query_params.get("scope")
        category = self.request.query_params.get("category")
        if scope:
            queryset = queryset.filter(scope=scope.strip().lower())
        if category:
            queryset = queryset.filter(category=category.strip().lower())
        return queryset

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        _audit(self.request.user, "commission.created", "commission_rule", instance.public_id,
               CommissionRuleSerializer(instance).data)
        _notify_other_managers(self.request.user, "تغییر نرخ پورسانت",
                               f"{instance.get_scope_display()} / {instance.category}: {instance.rate_percent}٪", instance.public_id)



class CommissionChargeLedgerView(generics.ListAPIView):
    """Manager-only, read-only ledger of assessed commission snapshots."""
    serializer_class = CommissionChargeSerializer
    permission_classes = [IsPlatformManager]
    queryset = CommissionCharge.objects.select_related("rule").all()

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for field in ("scope", "category", "currency", "target_type"):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value.strip().lower() if field != "currency" else value.strip().upper()})
        return queryset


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
            code=OuterRef("code"), effective_at__lte=timezone.now()
        ).order_by("-effective_at", "-created_at").values("pk")[:1]
        return qs.filter(pk=Subquery(latest), is_active=True)

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        _audit(self.request.user, "subscription_plan.created", "subscription_plan", instance.public_id,
               SubscriptionPlanSerializer(instance).data)
        voting_summary = (
            f"رأی: {'فعال' if instance.voting_enabled else 'غیرفعال'}، "
            f"وزن: {instance.voting_weight}، حوزه‌ها: {', '.join(instance.voting_scopes) or 'بدون حق رأی'}، "
            f"سقف: {instance.votes_per_period} رأی در هر {instance.vote_period_days} روز"
        )
        _notify_other_managers(self.request.user, "نسخه جدید تنظیمات اشتراک",
                               f"{instance.title}: {instance.amount} {instance.currency}؛ {voting_summary}", instance.public_id)


class DiscountCodeListCreateView(generics.ListCreateAPIView):
    serializer_class = DiscountCodeSerializer
    permission_classes = [IsPlatformManager]
    queryset = DiscountCode.objects.select_related("created_by").prefetch_related("redemptions").all()

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        _audit(self.request.user, "discount_code.created", "discount_code", instance.public_id,
               DiscountCodeSerializer(instance).data)
        _notify_other_managers(self.request.user, "کد تخفیف جدید ایجاد شد", instance.code, instance.public_id)


class DiscountCodeDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = DiscountCodeSerializer
    permission_classes = [IsPlatformManager]
    lookup_field = "public_id"
    queryset = DiscountCode.objects.select_related("created_by").prefetch_related("redemptions").all()

    def perform_update(self, serializer):
        instance = self.get_object()
        before = DiscountCodeSerializer(instance).data
        updated = serializer.save()
        _audit(self.request.user, "discount_code.updated", "discount_code", updated.public_id,
               DiscountCodeSerializer(updated).data, before)
        _notify_other_managers(self.request.user, "کد تخفیف تغییر کرد", updated.code, updated.public_id)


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
