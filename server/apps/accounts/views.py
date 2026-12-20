import hashlib
import hmac
import logging
import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.core.validators import URLValidator, validate_email
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from rest_framework import generics, permissions, serializers
from rest_framework.response import Response
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .serializers import AuditedTokenObtainPairSerializer, TrackedTokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from .models import PhoneVerification, SecurityAuditEvent, phone_validator
from .audit import record_security_event
from .serializers import CurrentUserSerializer, RegistrationSerializer
from .sms import send_verification_code
from .session_tracking import track_refresh_token
from .models import AccountSession, PlatformAdministrator, PlatformAdminMessage

User = get_user_model()
logger = logging.getLogger(__name__)

class PasswordLoginThrottle(AnonRateThrottle):
    scope = "password_login"


class PasswordLoginView(TokenObtainPairView):
    serializer_class = AuditedTokenObtainPairSerializer
    throttle_classes = [PasswordLoginThrottle]


class RegistrationThrottle(AnonRateThrottle):
    scope = "registration"
class PasswordResetRequestThrottle(AnonRateThrottle):
    scope = "password_reset"
class PhoneSendThrottle(UserRateThrottle):
    scope = "phone_send"
class PhoneVerifyThrottle(UserRateThrottle):
    scope = "phone_verify"
class LoginOTPRequestThrottle(AnonRateThrottle):
    scope = "login_otp_request"
class LoginOTPVerifyThrottle(AnonRateThrottle):
    scope = "login_otp_verify"

class PlatformAdminMessageThrottle(UserRateThrottle):
    scope = "platform_admin_message"

def _phone_digest(code):
    return hmac.new(settings.SECRET_KEY.encode(), code.encode(), hashlib.sha256).hexdigest()

class RegisterView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [RegistrationThrottle]

class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetRequestThrottle]
    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        if email and len(email) <= 254:
            for user in User.objects.filter(email__iexact=email, is_active=True).exclude(email=""):
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                reset_url = f"{settings.PASSWORD_RESET_FRONTEND_URL}?uid={uid}&token={token}"
                try:
                    send_mail("بازیابی رمز عبور ایده‌آفرین",
                        f"برای انتخاب رمز جدید، این پیوند را باز کنید:\n{reset_url}\nاگر این درخواست از طرف شما نبوده، این پیام را نادیده بگیرید.",
                        settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
                except Exception:
                    # خطای سرویس ایمیل نباید وجود یا عدم وجود حساب را افشا کند.
                    logger.exception("Password reset email delivery failed")
        return Response({"detail": "اگر حساب فعالی با این ایمیل وجود داشته باشد، راهنمای بازیابی ارسال می‌شود."})

class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetRequestThrottle]
    def post(self, request):
        uid, token, new_password = request.data.get("uid"), request.data.get("token"), request.data.get("new_password")
        if not all(isinstance(value, str) and value for value in (uid, token, new_password)):
            raise serializers.ValidationError({"detail": "اطلاعات بازیابی کامل نیست."})
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(uid)), is_active=True)
        except (ValueError, TypeError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError({"detail": "پیوند بازیابی معتبر نیست یا منقضی شده است."})
        if not default_token_generator.check_token(user, token):
            raise serializers.ValidationError({"detail": "پیوند بازیابی معتبر نیست یا منقضی شده است."})
        try:
            password_validation.validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)})
        # تغییر رمز باید تمام نشست‌های قبلی را نیز باطل کند.
        user.set_password(new_password)
        user.save(update_fields=["password"])
        for outstanding in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=outstanding)
        AccountSession.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=timezone.now())
        record_security_event(request, SecurityAuditEvent.EventType.PASSWORD_RESET, user=user)
        return Response({"detail": "رمز عبور با موفقیت تغییر کرد."})

class PhoneVerificationSendView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [PhoneSendThrottle]
    def post(self, request):
        phone = request.data.get("phone_number") or request.user.phone_number
        if not isinstance(phone, str) or not phone:
            raise serializers.ValidationError({"phone_number": "شماره موبایل را وارد کنید."})
        if request.user.phone_number and phone != request.user.phone_number:
            raise serializers.ValidationError({"phone_number": "ابتدا شماره را در پروفایل ثبت کنید."})
        try:
            phone_validator(phone)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"phone_number": list(exc.messages)})
        if User.objects.filter(phone_number=phone).exclude(pk=request.user.pk).exists():
            raise serializers.ValidationError({"phone_number": "این شماره قبلاً برای حساب دیگری ثبت شده است."})
        now = timezone.now()
        if PhoneVerification.objects.filter(user=request.user, purpose="verification", created_at__gte=now-timedelta(minutes=10)).count() >= 3:
            return Response({"detail": "تعداد درخواست‌ها بیش از حد مجاز است. بعداً تلاش کنید."}, status=429)
        code = f"{secrets.randbelow(1_000_000):06d}"
        verification = PhoneVerification.objects.create(user=request.user, phone_number=phone,
            code_digest=_phone_digest(code), purpose="verification", expires_at=now+timedelta(minutes=3))
        try:
            send_verification_code(phone, code)
        except Exception:
            verification.delete()
            raise
        return Response({"detail": "کد تأیید ارسال شد؛ اعتبار آن ۳ دقیقه است."})

class PhoneVerificationConfirmView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [PhoneVerifyThrottle]
    def post(self, request):
        code = request.data.get("code")
        if not isinstance(code, str) or len(code) != 6 or not code.isdigit():
            raise serializers.ValidationError({"code": "کد باید یک عدد شش‌رقمی باشد."})
        verification = PhoneVerification.objects.filter(user=request.user, purpose="verification", consumed_at__isnull=True,
            expires_at__gt=timezone.now()).first()
        if not verification:
            raise serializers.ValidationError({"detail": "کد معتبر یا فعالی پیدا نشد."})
        if verification.attempts >= 5:
            raise serializers.ValidationError({"detail": "تعداد تلاش‌های مجاز تمام شده است."})
        verification.attempts += 1
        verification.save(update_fields=["attempts"])
        if not hmac.compare_digest(verification.code_digest, _phone_digest(code)):
            raise serializers.ValidationError({"code": "کد واردشده صحیح نیست."})
        if User.objects.filter(phone_number=verification.phone_number).exclude(pk=request.user.pk).exists():
            raise serializers.ValidationError({"phone_number": "این شماره اکنون برای حساب دیگری ثبت شده است."})
        verification.consumed_at = timezone.now()
        verification.save(update_fields=["consumed_at"])
        request.user.phone_number = verification.phone_number
        request.user.phone_verified = True
        request.user.save(update_fields=["phone_number", "phone_verified", "updated_at"])
        record_security_event(request, SecurityAuditEvent.EventType.PHONE_VERIFIED, user=request.user)
        return Response({"detail": "شماره موبایل با موفقیت تأیید شد."})

class LoginOTPRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginOTPRequestThrottle]
    def post(self, request):
        phone = request.data.get("phone_number")
        if not isinstance(phone, str) or not phone:
            raise serializers.ValidationError({"phone_number": "شماره موبایل الزامی است."})
        try:
            phone_validator(phone)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"phone_number": list(exc.messages)})
        user = User.objects.filter(phone_number=phone, phone_verified=True, is_active=True).first()
        # پاسخ عمومی برای جلوگیری از تشخیص شماره‌های ثبت‌شده.
        if user:
            now = timezone.now()
            if PhoneVerification.objects.filter(user=user, purpose="login", created_at__gte=now-timedelta(minutes=10)).count() < 3:
                PhoneVerification.objects.filter(user=user, purpose="login", consumed_at__isnull=True).update(consumed_at=now)
                code = f"{secrets.randbelow(1_000_000):06d}"
                challenge = PhoneVerification.objects.create(user=user, phone_number=phone,
                    code_digest=_phone_digest(code), purpose="login", expires_at=now+timedelta(minutes=3))
                try:
                    send_verification_code(phone, code)
                except Exception:
                    challenge.delete()
                    raise
        return Response({"detail": "اگر حساب فعال و تأییدشده‌ای با این شماره وجود داشته باشد، کد ورود ارسال می‌شود."})

class LoginOTPConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginOTPVerifyThrottle]
    def post(self, request):
        phone, code = request.data.get("phone_number"), request.data.get("code")
        if not isinstance(phone, str) or not isinstance(code, str) or len(code) != 6 or not code.isdigit():
            raise serializers.ValidationError({"detail": "شماره یا کد واردشده معتبر نیست."})
        user = User.objects.filter(phone_number=phone, phone_verified=True, is_active=True).first()
        challenge = PhoneVerification.objects.filter(user=user, phone_number=phone, purpose="login",
            consumed_at__isnull=True, expires_at__gt=timezone.now()).first() if user else None
        if not challenge or challenge.attempts >= 5:
            raise serializers.ValidationError({"detail": "کد ورود معتبر یا فعال نیست."})
        challenge.attempts += 1
        challenge.save(update_fields=["attempts"])
        if not hmac.compare_digest(challenge.code_digest, _phone_digest(code)):
            raise serializers.ValidationError({"code": "کد ورود صحیح نیست."})
        challenge.consumed_at = timezone.now()
        challenge.save(update_fields=["consumed_at"])
        refresh = RefreshToken.for_user(user)
        record_security_event(request, SecurityAuditEvent.EventType.OTP_LOGIN, user=user)
        track_refresh_token(request, user, str(refresh))
        return Response({"refresh": str(refresh), "access": str(refresh.access_token),
                         "user": CurrentUserSerializer(user).data})

class TrackedTokenRefreshView(TokenRefreshView):
    serializer_class = TrackedTokenRefreshSerializer


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        token_value = request.data.get("refresh")
        if not isinstance(token_value, str) or not token_value:
            raise serializers.ValidationError({"refresh": "توکن تمدید الزامی است."})
        try:
            token = RefreshToken(token_value)
            if str(token["user_id"]) != str(request.user.pk):
                raise serializers.ValidationError({"refresh": "این توکن متعلق به حساب فعلی نیست."})
            token.blacklist()
            AccountSession.objects.filter(user=request.user, refresh_jti=str(token["jti"]),
                revoked_at__isnull=True).update(revoked_at=timezone.now())
            record_security_event(request, SecurityAuditEvent.EventType.LOGOUT, user=request.user)
        except (ValueError, TypeError, KeyError, TokenError):
            raise serializers.ValidationError({"refresh": "توکن معتبر نیست."})
        return Response({"detail": "از این نشست خارج شدید."})

class LogoutAllView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        # همه توکن‌های تمدید صادرشده برای این حساب باطل می‌شوند.
        for outstanding in OutstandingToken.objects.filter(user=request.user):
            BlacklistedToken.objects.get_or_create(token=outstanding)
        AccountSession.objects.filter(user=request.user, revoked_at__isnull=True).update(revoked_at=timezone.now())
        record_security_event(request, SecurityAuditEvent.EventType.LOGOUT_ALL, user=request.user)
        return Response({"detail": "همه نشست‌های مبتنی بر توکن تمدید باطل شدند."})


class SessionListView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        sessions = OutstandingToken.objects.filter(user=request.user).order_by("-created_at")
        metadata = {item.refresh_jti: item for item in AccountSession.objects.filter(
            user=request.user, revoked_at__isnull=True, expires_at__gt=timezone.now()
        )}
        results = []
        for item in sessions:
            revoked = BlacklistedToken.objects.filter(token=item).exists()
            if item.expires_at <= timezone.now() or revoked:
                continue
            details = metadata.get(item.jti)
            results.append({
                "jti": item.jti,
                "created_at": item.created_at,
                "expires_at": item.expires_at,
                "ip_address": details.ip_address if details else None,
                "user_agent": details.user_agent if details else "",
                "last_refreshed_at": details.last_refreshed_at if details else None,
            })
        return Response({"sessions": results})

class SessionRevokeView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, jti):
        outstanding = OutstandingToken.objects.filter(user=request.user, jti=jti).first()
        if not outstanding:
            raise serializers.ValidationError({"detail": "نشست موردنظر پیدا نشد."})
        BlacklistedToken.objects.get_or_create(token=outstanding)
        AccountSession.objects.filter(user=request.user, refresh_jti=jti,
            revoked_at__isnull=True).update(revoked_at=timezone.now())
        record_security_event(request, SecurityAuditEvent.EventType.SESSION_REVOKED, user=request.user,
                              details={"session_jti": jti})
        return Response({"detail": "نشست انتخاب‌شده باطل شد."})

class SecurityEventListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        # فقط رویدادهای حساب خود کاربر؛ سقف ثابت برای جلوگیری از پاسخ‌های حجیم.
        events = SecurityAuditEvent.objects.filter(user=request.user).order_by("-created_at")[:50]
        return Response({"events": [{
            "event_type": event.event_type,
            "event_label": event.get_event_type_display(),
            "success": event.success,
            "ip_address": event.ip_address,
            "user_agent": event.user_agent,
            "created_at": event.created_at,
        } for event in events]})


class CurrentUserView(generics.RetrieveUpdateAPIView):
    serializer_class = CurrentUserSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_object(self):
        return self.request.user


def _platform_admin_payload(profile):
    user = profile.user
    return {
        "public_id": str(user.public_id),
        "seat": profile.seat,
        "seat_label": profile.get_seat_display(),
        "username": user.username,
        "display_name": user.display_name or user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "position": profile.position,
        "bio": profile.bio,
        "avatar_url": profile.avatar_url,
        "profile_completed": profile.profile_completed,
    }


class PlatformAdminAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_admin_profile(self, request):
        profile = PlatformAdministrator.objects.select_related("user").filter(
            user=request.user, is_active=True, user__is_active=True
        ).first()
        if profile is None:
            # Do not reveal whether the private control panel exists to ordinary accounts.
            raise NotFound("صفحه پیدا نشد.")
        return profile

    @staticmethod
    def require_completed_profile(profile):
        if not profile.profile_completed:
            raise PermissionDenied("ابتدا مشخصات اولیه حساب مدیریتی را تکمیل کنید.")


class PlatformAdminMeView(PlatformAdminAPIView):
    def get(self, request):
        profile = self.get_admin_profile(request)
        peer = PlatformAdministrator.objects.select_related("user").filter(
            is_active=True, user__is_active=True
        ).exclude(pk=profile.pk).first()
        return Response({
            "admin": _platform_admin_payload(profile),
            "peer": _platform_admin_payload(peer) if peer else None,
            "profile_required": not profile.profile_completed,
            "equity_module_enabled": False,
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
        user.save(update_fields=["display_name", "first_name", "last_name", "email", "updated_at"])
        profile.position = position
        profile.bio = bio
        profile.avatar_url = avatar_url
        profile.profile_completed = True
        profile.save(update_fields=["position", "bio", "avatar_url", "profile_completed", "updated_at"])
        return Response({
            "admin": _platform_admin_payload(profile),
            "profile_required": False,
            "equity_module_enabled": False,
        })


class PlatformAdminUsersView(PlatformAdminAPIView):
    """Read-only, paginated account directory for the two platform founders."""

    def get(self, request):
        profile = self.get_admin_profile(request)
        self.require_completed_profile(profile)

        query = str(request.query_params.get("q", "")).strip()[:100]
        status = str(request.query_params.get("status", "all")).strip().lower()
        try:
            page = max(1, int(request.query_params.get("page", "1")))
        except (TypeError, ValueError):
            page = 1

        # Founder accounts are deliberately excluded from the general user directory.
        queryset = User.objects.exclude(
            pk__in=PlatformAdministrator.objects.values_list("user_id", flat=True)
        ).order_by("-created_at", "-pk")

        if status == "active":
            queryset = queryset.filter(is_active=True)
        elif status == "inactive":
            queryset = queryset.filter(is_active=False)
        elif status != "all":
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
        start = (page - 1) * page_size
        users = queryset[start:start + page_size]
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


class PlatformAdminOverviewView(PlatformAdminAPIView):
    def get(self, request):
        profile = self.get_admin_profile(request)
        self.require_completed_profile(profile)
        unread_messages = PlatformAdminMessage.objects.filter(
            recipient=request.user, read_at__isnull=True
        ).count()

        # Read-only aggregate counters across the platform's existing modules.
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
        }
        return Response({
            "admin": _platform_admin_payload(profile),
            "total_users": User.objects.count(),
            "active_users": User.objects.filter(is_active=True).count(),
            "unread_admin_messages": unread_messages,
            "platform_stats": platform_stats,
            "equity_module_enabled": False,
            "equity_data": None,
        })


class PlatformAdminMessagesView(PlatformAdminAPIView):
    throttle_classes = [PlatformAdminMessageThrottle]

    def get(self, request):
        profile = self.get_admin_profile(request)
        self.require_completed_profile(profile)
        peer = PlatformAdministrator.objects.select_related("user").filter(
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
            for item in PlatformAdministrator.objects.filter(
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

    def post(self, request):
        profile = self.get_admin_profile(request)
        self.require_completed_profile(profile)
        peer = PlatformAdministrator.objects.select_related("user").filter(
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
        return Response({
            "id": item.id,
            "body": item.body,
            "created_at": item.created_at,
            "read_at": None,
            "sender": _platform_admin_payload(profile),
            "recipient": _platform_admin_payload(peer),
            "is_mine": True,
        }, status=201)
