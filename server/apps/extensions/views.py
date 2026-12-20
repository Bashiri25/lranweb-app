from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Extension
from .serializers import ExtensionAdminSerializer, ExtensionPublicSerializer


ALLOWED_MANIFEST_KEYS = {"api_version", "capabilities", "minimum_platform_version"}
ALLOWED_CAPABILITIES = {"read_profile", "read_public_ideas", "send_notifications", "add_dashboard_widget"}


class EnabledExtensionListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = Extension.objects.filter(status=Extension.Status.ENABLED).order_by("name")
        return Response(ExtensionPublicSerializer(items, many=True).data)


class ExtensionSubmissionListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not request.user.is_superuser:
            return Response({"detail": "فقط مدیر کل می‌تواند فهرست افزونه‌ها را مدیریت کند."},
                            status=status.HTTP_403_FORBIDDEN)
        items = Extension.objects.all()
        return Response(ExtensionAdminSerializer(items, many=True).data)

    def post(self, request):
        if not request.user.is_superuser:
            return Response({"detail": "ثبت افزونه فقط برای مدیر کل مجاز است."},
                            status=status.HTTP_403_FORBIDDEN)
        serializer = ExtensionAdminSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        manifest = data.get("manifest") or {}
        if not isinstance(manifest, dict) or set(manifest) - ALLOWED_MANIFEST_KEYS:
            raise ValidationError({"manifest": "ساختار manifest یا کلیدهای آن مجاز نیست."})
        capabilities = manifest.get("capabilities", [])
        if (not isinstance(capabilities, list)
                or any(not isinstance(capability, str) or capability not in ALLOWED_CAPABILITIES for capability in capabilities)
                or len(capabilities) != len(set(capabilities))):
            raise ValidationError({"manifest": "یکی از دسترسی‌های افزونه مجاز نیست."})
        if data.get("status", Extension.Status.DRAFT) != Extension.Status.DRAFT:
            raise ValidationError({"status": "افزونه جدید باید با وضعیت پیش‌نویس ثبت شود و از چرخه بررسی عبور کند."})
        extension = serializer.save(submitted_by=request.user)
        return Response(ExtensionAdminSerializer(extension).data, status=status.HTTP_201_CREATED)


class ExtensionReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        if not request.user.is_superuser:
            return Response({"detail": "این عملیات فقط برای مدیر کل مجاز است."},
                            status=status.HTTP_403_FORBIDDEN)
        decision = request.data.get("decision")
        transitions = {
            "submit": Extension.Status.REVIEW,
            "approve": Extension.Status.APPROVED,
            "enable": Extension.Status.ENABLED,
            "disable": Extension.Status.DISABLED,
            "reject": Extension.Status.REJECTED,
        }
        if decision not in transitions:
            raise ValidationError({"decision": "تصمیم معتبر نیست."})
        allowed = {
            Extension.Status.DRAFT: {Extension.Status.REVIEW, Extension.Status.REJECTED},
            Extension.Status.REVIEW: {Extension.Status.APPROVED, Extension.Status.REJECTED},
            Extension.Status.APPROVED: {Extension.Status.ENABLED, Extension.Status.DISABLED},
            Extension.Status.ENABLED: {Extension.Status.DISABLED},
            Extension.Status.DISABLED: {Extension.Status.ENABLED},
            Extension.Status.REJECTED: set(),
        }
        with transaction.atomic():
            try:
                extension = Extension.objects.select_for_update().get(public_id=public_id)
            except Extension.DoesNotExist:
                return Response({"detail": "افزونه پیدا نشد."}, status=status.HTTP_404_NOT_FOUND)
            target = transitions[decision]
            if target not in allowed[extension.status]:
                raise ValidationError({"decision": "این تغییر وضعیت در چرخه فعلی مجاز نیست."})
            extension.status = target
            extension.reviewed_by = request.user
            extension.reviewed_at = timezone.now()
            extension.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
            return Response(ExtensionAdminSerializer(extension).data)
