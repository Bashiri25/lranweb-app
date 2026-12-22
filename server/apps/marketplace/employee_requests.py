from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, permissions
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import Notification
from apps.accounts.audit import record_security_event
from apps.accounts.models import SecurityAuditEvent
from .models import (
    PlatformAdminAccount, PlatformEmployeeRequest,
    PlatformEmployeeRequestDecision,
)
from .platform_controls import has_platform_permission


EMPLOYEE_REQUEST_PERMISSION = "marketplace.submit_employee_request"


def _has_platform_admin_mfa(request):
    auth = request.auth
    try:
        return auth is not None and auth.get("platform_admin_mfa") is True
    except AttributeError:
        return False


class EmployeeRequestSerializer(serializers.ModelSerializer):
    submitter_name = serializers.SerializerMethodField()
    reviewer_name = serializers.SerializerMethodField()

    class Meta:
        model = PlatformEmployeeRequest
        fields = [
            "public_id", "category", "subject", "body", "priority", "status",
            "resolution", "submitter_name", "reviewer_name", "created_at", "decided_at",
        ]
        read_only_fields = [
            "public_id", "status", "resolution", "submitter_name",
            "reviewer_name", "created_at", "decided_at",
        ]

    def get_submitter_name(self, obj):
        return obj.submitted_by.display_name or obj.submitted_by.username

    def get_reviewer_name(self, obj):
        if not obj.decided_by_id:
            return None
        return obj.decided_by.display_name or obj.decided_by.username


class EmployeeRequestDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=("approved", "rejected"))
    resolution = serializers.CharField(required=False, allow_blank=True, max_length=1500)


class EmployeeRequestListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        is_primary_admin = PlatformAdminAccount.objects.filter(
            user=request.user, is_active=True
        ).exists()
        if is_primary_admin and not _has_platform_admin_mfa(request):
            raise PermissionDenied("برای مشاهده همه درخواست‌های کارکنان، ورود دومرحله‌ای مدیر لازم است.")
        queryset = PlatformEmployeeRequest.objects.select_related(
            "submitted_by", "decided_by"
        )
        if not is_primary_admin:
            queryset = queryset.filter(submitted_by=request.user)
        return Response(EmployeeRequestSerializer(queryset[:200], many=True).data)

    @transaction.atomic
    def post(self, request):
        if not has_platform_permission(request.user, EMPLOYEE_REQUEST_PERMISSION):
            raise PermissionDenied("دسترسی ارسال درخواست کارکنان برای حساب شما فعال نیست.")
        serializer = EmployeeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save(submitted_by=request.user)

        admin_ids = list(PlatformAdminAccount.objects.filter(
            is_active=True
        ).values_list("user_id", flat=True))
        notifications = [
            Notification(
                recipient_id=admin_id,
                actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="درخواست جدید یکی از کارکنان",
                body=item.subject[:500],
                target_type="platform_employee_request",
                target_id=str(item.public_id),
            )
            for admin_id in admin_ids
            if admin_id != request.user.id
        ]
        if notifications:
            Notification.objects.bulk_create(notifications)
        record_security_event(
            request, SecurityAuditEvent.EventType.EMPLOYEE_REQUEST_SUBMITTED,
            details={"target_type": "platform_employee_request", "target_id": str(item.public_id),
                     "category": item.category, "priority": item.priority},
            raise_on_error=True,
        )
        return Response(EmployeeRequestSerializer(item).data, status=201)


class EmployeeRequestDecisionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        if not PlatformAdminAccount.objects.filter(
            user=request.user, is_active=True
        ).exists():
            raise PermissionDenied("فقط یکی از دو مدیر اصلی می‌تواند درخواست کارکنان را بررسی کند.")
        if not _has_platform_admin_mfa(request):
            raise PermissionDenied("برای بررسی درخواست کارکنان، ورود دومرحله‌ای مدیر لازم است.")

        serializer = EmployeeRequestDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            item = PlatformEmployeeRequest.objects.select_for_update().select_related(
                "submitted_by"
            ).get(public_id=public_id)
        except PlatformEmployeeRequest.DoesNotExist:
            raise NotFound("درخواست کارکنان پیدا نشد.")

        if item.status != PlatformEmployeeRequest.Status.PENDING:
            raise ValidationError("این درخواست قبلاً تعیین تکلیف شده است.")
        if item.submitted_by_id == request.user.id:
            raise PermissionDenied("ثبت‌کننده درخواست نمی‌تواند درخواست خودش را تعیین تکلیف کند.")

        decision = serializer.validated_data["decision"]
        resolution = serializer.validated_data.get("resolution", "").strip()
        if decision == "rejected" and not resolution:
            raise ValidationError({"resolution": "برای رد درخواست، ذکر دلیل الزامی است."})

        now = timezone.now()
        PlatformEmployeeRequestDecision.objects.create(
            request=item, actor=request.user, decision=decision, resolution=resolution
        )
        item.status = decision
        item.decided_by = request.user
        item.resolution = resolution
        item.decided_at = now
        item.save(update_fields=["status", "decided_by", "resolution", "decided_at"])

        record_security_event(
            request, SecurityAuditEvent.EventType.EMPLOYEE_REQUEST_DECIDED,
            details={"target_type": "platform_employee_request", "target_id": str(item.public_id),
                     "decision": decision},
            raise_on_error=True,
        )
        Notification.objects.create(
            recipient=item.submitted_by,
            actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="درخواست شما بررسی شد",
            body=("درخواست شما تأیید شد." if decision == "approved" else "درخواست شما رد شد: " + resolution)[:500],
            target_type="platform_employee_request",
            target_id=str(item.public_id),
        )
        return Response(EmployeeRequestSerializer(item).data)
