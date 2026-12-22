from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator, validate_email
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import permissions, serializers
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.accounts.audit import record_security_event
from apps.accounts.models import PlatformAdminMessage, SecurityAuditEvent, UserSession
from apps.marketplace.models import (
    PlatformAdminAccount, PlatformEmployeeRequest, PlatformEquityHolding,
    PlatformEquityTransferRequest,
)
from apps.notifications.models import Notification

User = get_user_model()


def _platform_admin_payload(profile):
    user = profile.user
    return {
        "slot": profile.slot,
        "slot_label": profile.get_slot_display(),
        "username": user.username,
        "public_id": str(user.public_id),
        "display_name": profile.display_name or user.display_name or user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "position": profile.position,
        "bio": profile.bio,
        "avatar_url": profile.avatar_url,
        "profile_completed": profile.profile_completed,
        "is_active": profile.is_active and user.is_active,
    }


class PlatformAdminMessageThrottle(UserRateThrottle):
    scope = "platform_admin_message"


class PlatformAdminAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_admin_profile(self, request):
        profile = PlatformAdminAccount.objects.select_related("user").filter(
            user=request.user, is_active=True, user__is_active=True
        ).first()
        if profile is None:
            raise NotFound("صفحه پیدا نشد.")
        auth = request.auth
        if auth is None or auth.get("platform_admin_mfa") is not True:
            raise PermissionDenied("برای ورود به پنل مدیران، احراز هویت دومرحله‌ای لازم است.")
        return profile

    @staticmethod
    def require_completed_profile(profile):
        if not profile.profile_completed:
            raise PermissionDenied("ابتدا مشخصات اولیه حساب مدیریتی را تکمیل کنید.")


class PlatformAdminMeView(PlatformAdminAPIView):
    def get(self, request):
        profile = self.get_admin_profile(request)
        peer = PlatformAdminAccount.objects.select_related("user").filter(
            is_active=True, user__is_active=True
        ).exclude(pk=profile.pk).first()
        return Response({
            "admin": _platform_admin_payload(profile),
            "peer": _platform_admin_payload(peer) if peer else None,
            "profile_required": not profile.profile_completed,
            "equity_module_enabled": True,
        })


class PlatformAdminProfileView(PlatformAdminAPIView):
    @transaction.atomic
    def patch(self, request):
        profile = self.get_admin_profile(request)
        user = profile.user
        display_name = str(request.data.get("display_name", user.display_name)).strip()
        position = str(request.data.get("position", profile.position)).strip()
        first_name = str(request.data.get("first_name", user.first_name)).strip()
        last_name = str(request.data.get("last_name", user.last_name)).strip()
        email = str(request.data.get("email", user.email)).strip().lower()
        bio = str(request.data.get("bio", profile.bio)).strip()
        avatar_url = str(request.data.get("avatar_url", profile.avatar_url)).strip()

        if not display_name or len(display_name) > 120:
            raise serializers.ValidationError({"display_name": "نام نمایشی الزامی و حداکثر ۱۲۰ نویسه است."})
        if not position or len(position) > 120:
            raise serializers.ValidationError({"position": "عنوان یا سمت کاری الزامی و حداکثر ۱۲۰ نویسه است."})
        if len(first_name) > 150 or len(last_name) > 150 or len(email) > 254 or len(bio) > 1000:
            raise serializers.ValidationError({"detail": "یکی از فیلدها بیش از حد مجاز طولانی است."})
        if email:
            try:
                validate_email(email)
            except DjangoValidationError:
                raise serializers.ValidationError({"email": "نشانی ایمیل معتبر نیست."})
            if User.objects.exclude(pk=user.pk).filter(email__iexact=email).exists():
                raise serializers.ValidationError({"email": "این ایمیل قبلاً استفاده شده است."})
        if avatar_url:
            try:
                URLValidator(schemes=["https"])(avatar_url)
            except DjangoValidationError:
                raise serializers.ValidationError({"avatar_url": "نشانی تصویر باید یک URL معتبر HTTPS باشد."})
            if len(avatar_url) > 500:
                raise serializers.ValidationError({"avatar_url": "نشانی تصویر بیش از حد طولانی است."})

        user.display_name = display_name
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.is_profile_complete = True
        user.save(update_fields=[
            "display_name", "first_name", "last_name", "email",
            "is_profile_complete", "updated_at",
        ])
        profile.display_name = display_name
        profile.position = position
        profile.bio = bio
        profile.avatar_url = avatar_url
        profile.profile_completed = True
        profile.save(update_fields=[
            "display_name", "position", "bio", "avatar_url",
            "profile_completed", "updated_at",
        ])
        record_security_event(
            request, SecurityAuditEvent.EventType.PLATFORM_ADMIN_PROFILE_UPDATED,
            user=user, details={"slot": profile.slot}, raise_on_error=True,
        )
        return Response({
            "admin": _platform_admin_payload(profile),
            "profile_required": False,
            "equity_module_enabled": True,
        })


class PlatformAdminUsersView(PlatformAdminAPIView):
    """Read-only, paginated account directory; founder accounts are excluded."""

    def get(self, request):
        profile = self.get_admin_profile(request)
        self.require_completed_profile(profile)
        query = str(request.query_params.get("q", "")).strip()[:100]
        account_status = str(request.query_params.get("status", "all")).strip().lower()
        try:
            page = max(1, int(request.query_params.get("page", "1")))
        except (TypeError, ValueError):
            page = 1

        admin_ids = PlatformAdminAccount.objects.values_list("user_id", flat=True)
        queryset = User.objects.exclude(pk__in=admin_ids).order_by("-created_at", "-pk")
        if account_status == "active":
            queryset = queryset.filter(is_active=True)
        elif account_status == "inactive":
            queryset = queryset.filter(is_active=False)
        elif account_status != "all":
            raise serializers.ValidationError({"status": "وضعیت انتخاب‌شده معتبر نیست."})
        if query:
            queryset = queryset.filter(
                Q(username__icontains=query)
                | Q(display_name__icontains=query)
                | Q(first_name__icontains=query)
                | Q(last_name__icontains=query)
                | Q(email__icontains=query)
                | Q(phone_number__icontains=query)
            )

        total = queryset.count()
        page_size = 25
        total_pages = max(1, (total + page_size - 1) // page_size)
        page = min(page, total_pages)
        users = queryset[(page - 1) * page_size:page * page_size]
        return Response({
            "count": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "users": [{
                "public_id": str(user.public_id),
                "username": user.username,
                "display_name": user.display_name or user.get_full_name() or user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "phone_number": user.phone_number or "",
                "phone_verified": user.phone_verified,
                "city": user.city,
                "roles": user.roles if isinstance(user.roles, list) else [],
                "profile_complete": user.is_profile_complete,
                "is_active": user.is_active,
                "joined_at": user.created_at,
            } for user in users],
        })


class PlatformAdminUserDetailView(PlatformAdminAPIView):
    """Read-only account, session metadata and security history for primary admins."""

    def get(self, request, public_id):
        profile = self.get_admin_profile(request)
        self.require_completed_profile(profile)
        admin_ids = PlatformAdminAccount.objects.values_list("user_id", flat=True)
        user = User.objects.filter(public_id=public_id).exclude(pk__in=admin_ids).first()
        if user is None:
            raise NotFound("کاربر پیدا نشد.")

        now = timezone.now()
        sessions = UserSession.objects.filter(user=user).order_by("-created_at")[:50]
        events = SecurityAuditEvent.objects.filter(user=user).order_by("-created_at")[:50]
        return Response({
            "user": {
                "public_id": str(user.public_id),
                "username": user.username,
                "display_name": user.display_name or user.get_full_name() or user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "phone_number": user.phone_number or "",
                "phone_verified": user.phone_verified,
                "city": user.city,
                "roles": user.roles if isinstance(user.roles, list) else [],
                "profile_complete": user.is_profile_complete,
                "is_active": user.is_active,
                "joined_at": user.created_at,
                "updated_at": user.updated_at,
            },
            "sessions": [{
                "public_id": str(item.id),
                "ip_address": item.ip_address,
                "user_agent": item.user_agent,
                "created_at": item.created_at,
                "last_seen_at": item.last_seen_at,
                "expires_at": item.expires_at,
                "revoked_at": item.revoked_at,
                "is_active": item.revoked_at is None and item.expires_at > now,
            } for item in sessions],
            "security_events": [{
                "public_id": str(item.public_id),
                "event_type": item.event_type,
                "event_label": item.get_event_type_display(),
                "success": item.success,
                "ip_address": item.ip_address,
                "user_agent": item.user_agent,
                "created_at": item.created_at,
            } for item in events],
            "limits": {"sessions": 50, "security_events": 50},
        })


class PlatformAdminOverviewView(PlatformAdminAPIView):
    def get(self, request):
        profile = self.get_admin_profile(request)
        self.require_completed_profile(profile)
        unread_messages = PlatformAdminMessage.objects.filter(
            recipient=request.user, read_at__isnull=True
        ).count()

        from apps.ideas.models import Idea, IdeaStatus
        from apps.teams.models import Team
        from apps.experts.models import ExpertProfile, ServiceListing
        from apps.marketplace.models import Product, Order
        from apps.workspace.models import Workspace, Task
        from apps.messaging.models import Conversation, CommunityGroup
        from apps.notifications.models import Notification
        from apps.documents.models import SecureDocument
        from apps.investments.models import InvestmentProposal
        from apps.legal.models import Agreement
        from apps.ai_gateway.models import AIUsage
        from apps.calendar.models import CalendarEvent
        from apps.organization.models import DirectorInvestment, OrganizationRequest, ShareTransferRequest

        platform_stats = {
            "ideas_total": Idea.objects.count(),
            "ideas_published": Idea.objects.filter(status=IdeaStatus.PUBLISHED).count(),
            "teams_total": Team.objects.count(),
            "verified_experts": ExpertProfile.objects.filter(verified=True).count(),
            "active_services": ServiceListing.objects.filter(status=ServiceListing.Status.ACTIVE).count(),
            "active_products": Product.objects.filter(status=Product.Status.ACTIVE).count(),
            "orders_total": Order.objects.count(),
            "workspaces_total": Workspace.objects.count(),
            "open_tasks": Task.objects.exclude(status=Task.Status.DONE).count(),
            "conversations_total": Conversation.objects.count(),
            "community_groups_total": CommunityGroup.objects.count(),
            "pending_investment_proposals": InvestmentProposal.objects.filter(
                status__in=[InvestmentProposal.Status.SUBMITTED, InvestmentProposal.Status.UNDER_REVIEW]
            ).count(),
            "pending_agreements": Agreement.objects.filter(status=Agreement.Status.PENDING).count(),
            "active_documents": SecureDocument.objects.filter(is_active=True).count(),
            "ai_requests_total": AIUsage.objects.count(),
            "notifications_total": Notification.objects.count(),
            "calendar_events_total": CalendarEvent.objects.count(),
            "pending_employee_requests": PlatformEmployeeRequest.objects.filter(status="pending").count(),
            "pending_organization_requests": OrganizationRequest.objects.filter(status="pending").count(),
            "pending_share_transfers": ShareTransferRequest.objects.filter(status="pending").count(),
            "pending_director_investments": DirectorInvestment.objects.filter(status="submitted").count(),
        }
        equity_data = {
            "accounts": PlatformEquityHolding.objects.count(),
            "pending_transfers": PlatformEquityTransferRequest.objects.filter(status="pending").count(),
        }
        return Response({
            "admin": _platform_admin_payload(profile),
            "total_users": User.objects.count(),
            "active_users": User.objects.filter(is_active=True).count(),
            "unread_admin_messages": unread_messages,
            "platform_stats": platform_stats,
            "equity_module_enabled": True,
            "equity_data": equity_data,
        })


class PlatformAdminMessagesView(PlatformAdminAPIView):
    throttle_classes = [PlatformAdminMessageThrottle]

    def get(self, request):
        profile = self.get_admin_profile(request)
        self.require_completed_profile(profile)
        peer = PlatformAdminAccount.objects.select_related("user").filter(
            is_active=True, user__is_active=True
        ).exclude(pk=profile.pk).first()
        if peer is None:
            return Response({"peer": None, "messages": []})
        queryset = PlatformAdminMessage.objects.filter(
            sender__in=[request.user, peer.user],
            recipient__in=[request.user, peer.user],
        ).select_related("sender", "recipient").order_by("-created_at")[:200]
        messages = list(queryset)
        unread_ids = [
            item.id for item in messages
            if item.recipient_id == request.user.id and item.read_at is None
        ]
        read_time = timezone.now()
        if unread_ids:
            PlatformAdminMessage.objects.filter(id__in=unread_ids).update(read_at=read_time)
            for item in messages:
                if item.id in unread_ids:
                    item.read_at = read_time
        messages.reverse()
        profile_by_user_id = {
            item.user_id: item
            for item in PlatformAdminAccount.objects.filter(
                user__in=[request.user, peer.user], is_active=True
            ).select_related("user")
        }

        def serialize_message(item):
            sender_profile = profile_by_user_id.get(item.sender_id)
            recipient_profile = profile_by_user_id.get(item.recipient_id)
            return {
                "id": item.id,
                "body": item.body,
                "created_at": item.created_at,
                "read_at": item.read_at,
                "sender": _platform_admin_payload(sender_profile) if sender_profile else None,
                "recipient": _platform_admin_payload(recipient_profile) if recipient_profile else None,
                "is_mine": item.sender_id == request.user.id,
            }

        return Response({
            "peer": _platform_admin_payload(peer),
            "messages": [serialize_message(item) for item in messages],
        })

    @transaction.atomic
    def post(self, request):
        profile = self.get_admin_profile(request)
        self.require_completed_profile(profile)
        peer = PlatformAdminAccount.objects.select_related("user").filter(
            is_active=True, user__is_active=True
        ).exclude(pk=profile.pk).first()
        body = request.data.get("body")
        if peer is None:
            raise NotFound("مدیر دیگر در دسترس نیست.")
        if not isinstance(body, str) or not body.strip() or len(body.strip()) > 5000:
            raise serializers.ValidationError({"body": "متن پیام باید بین ۱ تا ۵۰۰۰ نویسه باشد."})
        item = PlatformAdminMessage.objects.create(
            sender=request.user, recipient=peer.user, body=body.strip()
        )
        Notification.objects.create(
            recipient=peer.user,
            actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="پیام جدید از مدیر اصلی",
            body=body.strip()[:500],
            target_type="platform_admin_message",
            target_id=str(item.pk),
        )
        return Response({
            "id": item.id,
            "body": item.body,
            "created_at": item.created_at,
            "read_at": None,
            "sender": _platform_admin_payload(profile),
            "recipient": _platform_admin_payload(peer),
            "is_mine": True,
        }, status=201)
