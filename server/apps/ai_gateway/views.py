from decimal import Decimal, ROUND_CEILING
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import permissions, throttling
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import AIProvider, AIUsage
from .providers import call_compatible_provider, ProviderError
from .serializers import AIRequestSerializer

MICROTOKEN = Decimal("1000000")
COST_QUANTUM = Decimal("0.00000001")

def _estimated_cost(provider, prompt_chars, max_output_tokens):
    # تخمین محافظه‌کارانه: برای جلوگیری از کم‌برآوردی، هر نویسه یک توکن رزرو می‌کند.
    input_tokens = prompt_chars  # conservative for Persian text and code
    input_cost = Decimal(input_tokens) * provider.input_cost_per_million / MICROTOKEN
    output_cost = Decimal(max_output_tokens) * provider.output_cost_per_million / MICROTOKEN
    return (input_cost + output_cost).quantize(COST_QUANTUM, rounding=ROUND_CEILING)

def _daily_spend(queryset):
    return queryset.filter(created_at__gte=timezone.localtime().replace(
        hour=0, minute=0, second=0, microsecond=0
    )).aggregate(total=Sum("estimated_cost"))["total"] or Decimal("0")

class AIRequestView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [throttling.ScopedRateThrottle]
    throttle_scope = "ai_request"

    def post(self, request):
        serializer = AIRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data["privacy_level"] != "normal" and not data["allow_external_processing"]:
            usage = AIUsage.objects.create(user=request.user, provider_code="none", model_name="none",
                feature=data["feature"], privacy_level=data["privacy_level"],
                prompt_chars=len(data["prompt"]), status=AIUsage.Status.BLOCKED, error_code="consent_required")
            return Response({"detail": "برای پردازش بیرونی این محتوا باید رضایت صریح بدهی.",
                             "usage_id": str(usage.public_id)}, status=403)
        if data["privacy_level"] == "confidential":
            return Response({"detail": "پردازش ابری محتوای محرمانه فعلاً غیرفعال است؛ ابتدا باید مدل محلی امن پیکربندی شود."}, status=403)

        # قفل ردیف ارائه‌دهنده، رزرو بودجه را در PostgreSQL سریالی می‌کند.
        # تراکنش پیش از درخواست شبکه‌ای تمام می‌شود تا قفل طولانی نماند.
        with transaction.atomic():
            provider = AIProvider.objects.select_for_update().filter(is_enabled=True).order_by("id").first()
            if not provider:
                return Response({"detail": "هیچ ارائه‌دهنده هوش مصنوعی پیکربندی نشده است."}, status=503)
            if not provider.input_cost_per_million or not provider.output_cost_per_million:
                return Response({"detail": "قیمت توکن‌های این مدل در تنظیمات ثبت نشده؛ درخواست برای جلوگیری از هزینه کنترل‌نشده متوقف شد."}, status=503)

            reserve = _estimated_cost(provider, len(data["prompt"]), data["max_output_tokens"])
            user_limit = Decimal(str(settings.AI_USER_DAILY_BUDGET))
            global_limit = Decimal(str(settings.AI_GLOBAL_DAILY_BUDGET))
            if reserve <= 0:
                return Response({"detail": "هزینه تخمینی درخواست معتبر نیست."}, status=503)

            user_spend = _daily_spend(AIUsage.objects.filter(user=request.user))
            global_spend = _daily_spend(AIUsage.objects.all())
            if user_spend + reserve > user_limit:
                AIUsage.objects.create(user=request.user, provider_code=provider.code, model_name=provider.model_name,
                    feature=data["feature"], privacy_level=data["privacy_level"], prompt_chars=len(data["prompt"]),
                    status=AIUsage.Status.BLOCKED, error_code="user_daily_budget_exceeded")
                return Response({"detail": "سقف مصرف روزانه حساب شما رسیده است.",
                                 "daily_limit": str(user_limit)}, status=429)
            if global_spend + reserve > global_limit:
                AIUsage.objects.create(user=request.user, provider_code=provider.code, model_name=provider.model_name,
                    feature=data["feature"], privacy_level=data["privacy_level"], prompt_chars=len(data["prompt"]),
                    status=AIUsage.Status.BLOCKED, error_code="global_daily_budget_exceeded")
                return Response({"detail": "سقف هزینه روزانه کل سامانه رسیده است."}, status=429)

            usage = AIUsage.objects.create(user=request.user, provider_code=provider.code,
                model_name=provider.model_name, feature=data["feature"], privacy_level=data["privacy_level"],
                prompt_chars=len(data["prompt"]), estimated_cost=reserve)

        try:
            result = call_compatible_provider(provider, data["prompt"], data["max_output_tokens"])
        except ProviderError as exc:
            usage.status = AIUsage.Status.FAILED
            usage.error_code = str(exc)
            usage.save(update_fields=["status", "error_code"])
            return Response({"detail": "سرویس هوش مصنوعی در دسترس نیست.", "usage_id": str(usage.public_id)}, status=502)

        input_tokens = result["input_tokens"]
        output_tokens = result["output_tokens"]
        if isinstance(input_tokens, int) and isinstance(output_tokens, int) and input_tokens >= 0 and output_tokens >= 0:
            actual = (Decimal(input_tokens) * provider.input_cost_per_million / MICROTOKEN
                      + Decimal(output_tokens) * provider.output_cost_per_million / MICROTOKEN)
            usage.input_tokens = input_tokens
            usage.output_tokens = output_tokens
            usage.estimated_cost = actual.quantize(COST_QUANTUM, rounding=ROUND_CEILING)
            usage.save(update_fields=["input_tokens", "output_tokens", "estimated_cost"])
        usage.status = AIUsage.Status.SUCCEEDED
        usage.response_chars = len(result["answer"])
        usage.save(update_fields=["status", "response_chars"])
        return Response({"answer": result["answer"], "usage_id": str(usage.public_id),
                         "provider": provider.display_name, "estimated_cost": str(usage.estimated_cost),
                         "currency": "USD"})
