from rest_framework import permissions, throttling
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import AIProvider, AIUsage
from .providers import call_compatible_provider, ProviderError
from .serializers import AIRequestSerializer
from apps.organization.services import record_internal_service_usage

class AIRequestView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [throttling.ScopedRateThrottle]
    throttle_scope = "ai_request"

    def post(self, request):
        serializer = AIRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        # اسناد حساس/محرمانه بدون رضایت صریح هرگز به ارائه‌دهنده بیرونی ارسال نمی‌شوند.
        if not data["allow_external_processing"]:
            usage = AIUsage.objects.create(user=request.user, provider_code="none", model_name="none",
                feature=data["feature"], privacy_level=data["privacy_level"],
                prompt_chars=len(data["prompt"]), status=AIUsage.Status.BLOCKED, error_code="consent_required")
            return Response({"detail": "برای پردازش بیرونی این محتوا باید رضایت صریح بدهی.", "usage_id": str(usage.public_id)}, status=403)
        if data["privacy_level"] == "confidential":
            return Response({"detail": "پردازش ابری محتوای محرمانه فعلاً غیرفعال است؛ ابتدا باید مدل محلی امن پیکربندی شود."}, status=403)
        provider = AIProvider.objects.filter(is_enabled=True).first()
        if not provider:
            return Response({"detail": "هیچ ارائه‌دهنده هوش مصنوعی پیکربندی نشده است."}, status=503)
        usage = AIUsage.objects.create(user=request.user, provider_code=provider.code, model_name=provider.model_name,
            feature=data["feature"], privacy_level=data["privacy_level"], prompt_chars=len(data["prompt"]))
        try:
            answer = call_compatible_provider(provider, data["prompt"])
        except ProviderError as exc:
            usage.status = AIUsage.Status.FAILED
            usage.error_code = str(exc)
            usage.save(update_fields=["status", "error_code"])
            return Response({"detail": "سرویس هوش مصنوعی در دسترس نیست.", "usage_id": str(usage.public_id)}, status=502)
        usage.status = AIUsage.Status.SUCCEEDED
        usage.response_chars = len(answer)
        usage.save(update_fields=["status", "response_chars"])
        record_internal_service_usage(
            beneficiary=request.user,
            service_code="ai." + data["feature"],
            description="استفاده داخلی از دستیار هوشمند",
            reference=str(usage.public_id),
        )
        return Response({"answer": answer, "usage_id": str(usage.public_id), "provider": provider.display_name})
