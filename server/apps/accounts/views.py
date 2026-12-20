import hashlib
import hmac
import secrets
import uuid
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.utils import timezone
from django.db import models, transaction
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from rest_framework import generics, permissions, serializers
from rest_framework.response import Response
from rest_framework.exceptions import APIException, NotFound, PermissionDenied, ValidationError
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from .models import GoogleIdentity, LoginOTPAttemptState, PhoneVerification, SecurityAuditEvent, UserConnection, UserDevice, UserSession, UserRating, UserRatingReport, UserRatingReportAppeal, UserRatingModerationAudit, phone_validator
from .audit import record_security_event
from .serializers import (
    CurrentUserSerializer, RegistrationSerializer, SanctionAwareTokenObtainPairSerializer,
    SessionAwareTokenRefreshSerializer,
)
from .sms import send_verification_code
from .device_tracking import record_login_device, register_login_session
from apps.commercial.permissions import IsPlatformManager
from apps.commercial.models import PlatformManagerAccount
from apps.notifications.models import Notification

User = get_user_model()

class PasswordLoginThrottle(AnonRateThrottle):
    """Limit password/JWT login attempts by source IP."""
    scope = "password_login"


class TokenRefreshThrottle(AnonRateThrottle):
    """Prevent abusive refresh-token endpoint traffic."""
    scope = "token_refresh"


class PeerRatingThrottle(UserRateThrottle):
    """Limit bulk reputation manipulation by one account."""
    scope = "peer_rating"


class ThrottledTokenObtainPairView(TokenObtainPairView):
    serializer_class = SanctionAwareTokenObtainPairSerializer
    throttle_classes = [PasswordLoginThrottle]


class ThrottledTokenRefreshView(TokenRefreshView):
    serializer_class = SessionAwareTokenRefreshSerializer
    throttle_classes = [TokenRefreshThrottle]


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

class GoogleLoginThrottle(AnonRateThrottle):
    scope = "google_login"


class PasswordChangeThrottle(UserRateThrottle):
    scope = "password_change"


def _verify_google_id_token(raw_token):
    client_id = getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "")
    if not client_id:
        raise APIException("ورود با گوگل هنوز در تنظیمات سرور فعال نشده است.")
    if not isinstance(raw_token, str) or not raw_token or len(raw_token) > 8192:
        raise ValidationError({"id_token": "توکن گوگل معتبر نیست."})
    try:
        from google.auth.transport.requests import Request as GoogleRequest
        from google.oauth2 import id_token
        claims = id_token.verify_oauth2_token(raw_token, GoogleRequest(), audience=client_id)
    except Exception:
        raise ValidationError({"id_token": "اعتبار توکن گوگل تأیید نشد؛ دوباره تلاش کنید."})
    if claims.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise ValidationError({"id_token": "صادرکننده توکن گوگل معتبر نیست."})
    if claims.get("email_verified") is not True:
        raise ValidationError({"id_token": "ایمیل حساب گوگل باید تأییدشده باشد."})
    subject, email = claims.get("sub"), claims.get("email")
    if not isinstance(subject, str) or not subject or not isinstance(email, str) or not email:
        raise ValidationError({"id_token": "اطلاعات هویتی حساب گوگل کامل نیست."})
    return claims


def _issue_user_tokens(user, request=None):
    refresh = RefreshToken.for_user(user)
    device = record_login_device(request, user) if request is not None else None
    refresh_string = register_login_session(user, refresh, device)
    return {"refresh": refresh_string, "access": str(RefreshToken(refresh_string).access_token)}


class GoogleLoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [GoogleLoginThrottle]

    @transaction.atomic
    def post(self, request):
        claims = _verify_google_id_token(request.data.get("id_token"))
        identity = GoogleIdentity.objects.select_for_update().select_related("user").filter(
            subject=claims["sub"]
        ).first()
        if identity:
            user = identity.user
            if not user.is_active:
                raise PermissionDenied("این حساب غیرفعال است.")
            identity.email = claims["email"].lower()
            identity.save(update_fields=["email"])
        else:
            # Never silently attach Google to an existing password account by email.
            # The owner must first authenticate locally and use the explicit link endpoint.
            if User.objects.filter(email__iexact=claims["email"]).exists():
                raise ValidationError({
                    "detail": "برای اتصال گوگل به حساب فعلی، ابتدا با رمز عبور یا کد پیامکی وارد شوید و سپس اتصال گوگل را انجام دهید."
                })
            user = User.objects.create_user(
                username=f"google_{uuid.uuid4().hex}",
                email=claims["email"].lower(),
                display_name=str(claims.get("name", ""))[:120],
            )
            user.set_unusable_password()
            user.save(update_fields=["password"])
            GoogleIdentity.objects.create(
                user=user, subject=claims["sub"], email=claims["email"].lower()
            )
        tokens = _issue_user_tokens(user, request)
        record_security_event(request, SecurityAuditEvent.EventType.GOOGLE_LOGIN, user=user)
        return Response(tokens)


class GoogleIdentityLinkView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [GoogleLoginThrottle]

    @transaction.atomic
    def post(self, request):
        claims = _verify_google_id_token(request.data.get("id_token"))
        if not request.user.email or request.user.email.casefold() != claims["email"].casefold():
            raise ValidationError({"email": "ایمیل تأییدشده گوگل باید با ایمیل حساب فعلی یکسان باشد."})
        existing = GoogleIdentity.objects.select_for_update().filter(subject=claims["sub"]).first()
        if existing and existing.user_id != request.user.pk:
            raise ValidationError({"id_token": "این حساب گوگل قبلاً به حساب دیگری متصل شده است."})
        identity, created = GoogleIdentity.objects.get_or_create(
            user=request.user,
            defaults={"subject": claims["sub"], "email": claims["email"].lower()},
        )
        if not created and identity.subject != claims["sub"]:
            raise ValidationError({"id_token": "برای این حساب، یک حساب گوگل دیگر متصل است."})
        record_security_event(request, SecurityAuditEvent.EventType.GOOGLE_LINKED, user=request.user)
        return Response({"connected": True, "created": created})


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
            # Email is not unique on the user model. Only issue a reset link
            # when the address identifies exactly one active account.
            matching_users = User.objects.filter(
                email__iexact=email, is_active=True
            ).exclude(email="")
            if matching_users.count() == 1:
                user = matching_users.first()
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                reset_url = f"{settings.PASSWORD_RESET_FRONTEND_URL}?uid={uid}&token={token}"
                send_mail("بازیابی رمز عبور ایده‌آفرین",
                    f"برای انتخاب رمز جدید، این پیوند را باز کنید:\n{reset_url}\nاگر این درخواست از طرف شما نبوده، این پیام را نادیده بگیرید.",
                    settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
        return Response({"detail": "اگر حساب فعالی با این ایمیل وجود داشته باشد، راهنمای بازیابی ارسال می‌شود."})

class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetRequestThrottle]
    @transaction.atomic
    def post(self, request):
        uid, token, new_password = request.data.get("uid"), request.data.get("token"), request.data.get("new_password")
        if not all(isinstance(value, str) and value for value in (uid, token, new_password)):
            raise serializers.ValidationError({"detail": "اطلاعات بازیابی کامل نیست."})
        try:
            user = User.objects.select_for_update().get(pk=force_str(urlsafe_base64_decode(uid)), is_active=True)
        except (ValueError, TypeError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError({"detail": "پیوند بازیابی معتبر نیست یا منقضی شده است."})
        if not default_token_generator.check_token(user, token):
            raise serializers.ValidationError({"detail": "پیوند بازیابی معتبر نیست یا منقضی شده است."})
        try:
            password_validation.validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)})
        # تغییر رمز باید همه توکن‌های دسترسی و نشست‌های قبلی را نیز باطل کند.
        user.set_password(new_password)
        user.auth_token_version += 1
        user.save(update_fields=["password", "auth_token_version"])
        UserSession.objects.filter(user=user, is_active=True).update(
            is_active=False, revoked_at=timezone.now()
        )
        for outstanding in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=outstanding)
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
        # پس از ارسال موفق، همه کدهای قبلی این کاربرد را باطل می‌کنیم.
        PhoneVerification.objects.filter(
            user=request.user, purpose="verification", consumed_at__isnull=True
        ).exclude(pk=verification.pk).update(consumed_at=now)
        return Response({"detail": "کد تأیید ارسال شد؛ اعتبار آن ۳ دقیقه است."})

class PhoneVerificationConfirmView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [PhoneVerifyThrottle]
    @transaction.atomic
    def post(self, request):
        code = request.data.get("code")
        if not isinstance(code, str) or len(code) != 6 or not code.isdigit():
            raise serializers.ValidationError({"code": "کد باید یک عدد شش‌رقمی باشد."})
        verification = PhoneVerification.objects.select_for_update().filter(user=request.user, purpose="verification", consumed_at__isnull=True,
            expires_at__gt=timezone.now()).first()
        if not verification:
            raise serializers.ValidationError({"detail": "کد معتبر یا فعالی پیدا نشد."})
        if verification.attempts >= 5:
            raise serializers.ValidationError({"detail": "تعداد تلاش‌های مجاز تمام شده است."})
        verification.attempts += 1
        verification.save(update_fields=["attempts"])
        if not hmac.compare_digest(verification.code_digest, _phone_digest(code)):
            # Return a response so the failed-attempt counter commits with the transaction.
            return Response({"code": "کد واردشده صحیح نیست."}, status=400)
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

    @transaction.atomic
    def post(self, request):
        phone = request.data.get("phone_number")
        if not isinstance(phone, str) or not phone:
            raise serializers.ValidationError({"phone_number": "شماره موبایل الزامی است."})
        try:
            phone_validator(phone)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"phone_number": list(exc.messages)})

        # Serialize requests for the same account to prevent cooldown bypass.
        user = User.objects.select_for_update().filter(
            phone_number=phone, phone_verified=True, is_active=True
        ).first()
        if user:
            now = timezone.now()
            state, _ = LoginOTPAttemptState.objects.get_or_create(user=user)
            if state.locked_until and state.locked_until > now:
                remaining = max(1, int((state.locked_until - now).total_seconds()) + 1)
                minutes = max(1, (remaining + 59) // 60)
                return Response({
                    "detail": f"به‌دلیل ورود چندباره کد اشتباه، تا {minutes} دقیقه دیگر نمی‌توانید کد جدید دریافت کنید.",
                    "retry_after_seconds": remaining,
                }, status=429, headers={"Retry-After": str(remaining)})

            if PhoneVerification.objects.filter(
                user=user, purpose="login",
                created_at__gte=now-timedelta(minutes=10)
            ).count() < 3:
                code = f"{secrets.randbelow(1_000_000):06d}"
                challenge = PhoneVerification.objects.create(
                    user=user, phone_number=phone,
                    code_digest=_phone_digest(code), purpose="login",
                    expires_at=now+timedelta(minutes=3)
                )
                try:
                    send_verification_code(phone, code)
                except Exception:
                    challenge.delete()
                    raise
                PhoneVerification.objects.filter(
                    user=user, purpose="login", consumed_at__isnull=True
                ).exclude(pk=challenge.pk).update(consumed_at=now)

        return Response({
            "detail": "اگر حساب فعال و تأییدشده‌ای با این شماره وجود داشته باشد، کد ورود ارسال می‌شود. اعتبار هر کد ۳ دقیقه است."
        })


class LoginOTPConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginOTPVerifyThrottle]

    @transaction.atomic
    def post(self, request):
        phone, code = request.data.get("phone_number"), request.data.get("code")
        if not isinstance(phone, str) or not isinstance(code, str) or len(code) != 6 or not code.isdigit():
            raise serializers.ValidationError({"detail": "شماره یا کد واردشده معتبر نیست."})

        user = User.objects.select_for_update().filter(
            phone_number=phone, phone_verified=True, is_active=True
        ).first()
        if not user:
            raise serializers.ValidationError({"detail": "کد ورود معتبر یا فعال نیست؛ دوباره درخواست کد کنید."})

        state, _ = LoginOTPAttemptState.objects.get_or_create(user=user)
        now = timezone.now()
        if state.locked_until and state.locked_until > now:
            remaining = max(1, int((state.locked_until - now).total_seconds()) + 1)
            minutes = max(1, (remaining + 59) // 60)
            return Response({
                "detail": f"به‌دلیل ورود چندباره کد اشتباه، تا {minutes} دقیقه دیگر امکان ورود ندارید.",
                "retry_after_seconds": remaining,
            }, status=429, headers={"Retry-After": str(remaining)})

        challenge = PhoneVerification.objects.select_for_update().filter(
            user=user, phone_number=phone, purpose="login",
            consumed_at__isnull=True, expires_at__gt=now
        ).first()
        if not challenge:
            raise serializers.ValidationError({"detail": "کد ورود معتبر یا فعال نیست؛ دوباره درخواست کد کنید."})

        challenge.attempts += 1
        if not hmac.compare_digest(challenge.code_digest, _phone_digest(code)):
            # Failed attempts are tracked per account, not per individual OTP.
            state.failed_attempts += 1
            if state.failed_attempts >= 5:
                durations = (2, 5, 15, 30)
                duration_minutes = durations[min(state.consecutive_lockouts, len(durations) - 1)]
                state.failed_attempts = 0
                state.consecutive_lockouts += 1
                state.locked_until = now + timedelta(minutes=duration_minutes)
                state.save(update_fields=[
                    "failed_attempts", "consecutive_lockouts", "locked_until", "updated_at"
                ])
                PhoneVerification.objects.filter(
                    user=user, purpose="login", consumed_at__isnull=True
                ).update(consumed_at=now)
                challenge.attempts = max(challenge.attempts, 5)
                challenge.consumed_at = now
                challenge.save(update_fields=["attempts", "consumed_at"])
                record_security_event(
                    request, SecurityAuditEvent.EventType.OTP_LOGIN_FAILED, user=user,
                    success=False,
                    details={"failed_attempts": 5, "cooldown_minutes": duration_minutes},
                )
                return Response({
                    "code": "کد ورود صحیح نیست.",
                    "detail": f"۵ بار کد اشتباه وارد شد. برای امنیت حساب، تا {duration_minutes} دقیقه امکان دریافت کد جدید و ورود ندارید.",
                    "retry_after_seconds": duration_minutes * 60,
                }, status=429, headers={"Retry-After": str(duration_minutes * 60)})
            state.save(update_fields=["failed_attempts", "updated_at"])
            challenge.save(update_fields=["attempts"])
            record_security_event(
                request, SecurityAuditEvent.EventType.OTP_LOGIN_FAILED, user=user,
                success=False,
                details={"failed_attempts": state.failed_attempts, "cooldown_minutes": 0},
            )
            return Response({"code": "کد ورود صحیح نیست."}, status=400)

        challenge.consumed_at = now
        challenge.save(update_fields=["attempts", "consumed_at"])
        state.failed_attempts = 0
        state.consecutive_lockouts = 0
        state.locked_until = None
        state.save(update_fields=["failed_attempts", "consecutive_lockouts", "locked_until", "updated_at"])

        tokens = _issue_user_tokens(user, request)
        record_security_event(request, SecurityAuditEvent.EventType.OTP_LOGIN, user=user)
        return Response({**tokens, "user": CurrentUserSerializer(user).data})

class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        token_value = request.data.get("refresh")
        if not isinstance(token_value, str) or not token_value:
            raise serializers.ValidationError({"refresh": "توکن تمدید الزامی است."})
        try:
            token = RefreshToken(token_value)
            if str(token["user_id"]) != str(request.user.pk):
                raise serializers.ValidationError({"refresh": "این توکن متعلق به حساب فعلی نیست."})
            session_id = token.get("session_id")
            if session_id:
                session = UserSession.objects.select_for_update().filter(
                    user=request.user, session_id=session_id, is_active=True
                ).first()
                if session:
                    session.is_active = False
                    session.revoked_at = timezone.now()
                    session.save(update_fields=["is_active", "revoked_at"])
                    for candidate in OutstandingToken.objects.filter(
                        user=request.user, expires_at__gt=timezone.now()
                    ):
                        try:
                            candidate_refresh = RefreshToken(candidate.token)
                        except (TokenError, ValueError, TypeError):
                            continue
                        if str(candidate_refresh.get("session_id", "")) == str(session_id):
                            BlacklistedToken.objects.get_or_create(token=candidate)
            token.blacklist()
            record_security_event(
                request, SecurityAuditEvent.EventType.LOGOUT, user=request.user,
                details={"session_id": str(session_id) if session_id else None},
            )
        except (ValueError, TypeError, KeyError, TokenError):
            raise serializers.ValidationError({"refresh": "توکن معتبر نیست."})
        return Response({"detail": "از این نشست خارج شدید."})

class LogoutAllView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        # Revoke server-side sessions first. This waits for any in-flight refresh
        # holding a session row lock, so its rotated token is included below.
        UserSession.objects.filter(user=request.user, is_active=True).update(
            is_active=False, revoked_at=timezone.now()
        )
        request.user.auth_token_version += 1
        request.user.save(update_fields=["auth_token_version"])
        for outstanding in OutstandingToken.objects.filter(user=request.user):
            BlacklistedToken.objects.get_or_create(token=outstanding)
        record_security_event(request, SecurityAuditEvent.EventType.LOGOUT_ALL, user=request.user)
        return Response({"detail": "همه نشست‌های مبتنی بر توکن تمدید باطل شدند."})


class SessionListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        now = timezone.now()
        sessions = OutstandingToken.objects.filter(
            user=request.user, expires_at__gt=now
        ).annotate(
            is_revoked=models.Exists(
                BlacklistedToken.objects.filter(token_id=models.OuterRef("pk"))
            )
        ).filter(is_revoked=False).order_by("-created_at")
        return Response({"sessions": [{
            "jti": item.jti,
            "created_at": item.created_at,
            "expires_at": item.expires_at,
        } for item in sessions[:100]]})


class SessionRevokeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, jti):
        # Read first without locking the token row: refresh locks the session row
        # before rotating tokens, so revocation must use the same lock order.
        outstanding = OutstandingToken.objects.filter(
            user=request.user, jti=jti, expires_at__gt=timezone.now()
        ).first()
        if not outstanding:
            raise NotFound("نشست فعال متعلق به حساب شما پیدا نشد.")
        try:
            refresh = RefreshToken(outstanding.token)
            session_id = refresh.get("session_id")
        except (TokenError, ValueError, TypeError):
            session_id = None

        revoked_session = None
        created_any = False
        if session_id:
            revoked_session = UserSession.objects.select_for_update().filter(
                user=request.user, session_id=session_id, is_active=True
            ).first()
            if revoked_session:
                revoked_session.is_active = False
                revoked_session.revoked_at = timezone.now()
                revoked_session.save(update_fields=["is_active", "revoked_at"])
            # Include tokens rotated by a refresh that completed before this lock.
            for candidate in OutstandingToken.objects.filter(
                user=request.user, expires_at__gt=timezone.now()
            ):
                try:
                    candidate_refresh = RefreshToken(candidate.token)
                except (TokenError, ValueError, TypeError):
                    continue
                if str(candidate_refresh.get("session_id", "")) == str(session_id):
                    _, created = BlacklistedToken.objects.get_or_create(token=candidate)
                    created_any = created_any or created
        else:
            locked_token = OutstandingToken.objects.select_for_update().filter(
                pk=outstanding.pk, user=request.user
            ).first()
            if locked_token:
                _, created_any = BlacklistedToken.objects.get_or_create(token=locked_token)

        if created_any or revoked_session:
            record_security_event(
                request, SecurityAuditEvent.EventType.SESSION_REVOKED,
                user=request.user,
                details={"session_jti": jti, "session_id": str(session_id) if session_id else None},
            )
        return Response({"detail": "نشست انتخاب‌شده باطل شد."})


class UserConnectionsView(APIView):
    """فهرست ارتباط‌ها و ایجاد درخواست ارتباط با شناسه عمومی کاربر."""
    permission_classes = [permissions.IsAuthenticated]

    @staticmethod
    def _user_data(user):
        return {
            "public_id": str(user.public_id),
            "username": user.username,
            "display_name": user.display_name or user.username,
            "headline": user.headline,
            "city": user.city,
        }

    def get(self, request):
        rows = UserConnection.objects.filter(
            models.Q(requester=request.user) | models.Q(recipient=request.user)
        ).select_related("requester", "recipient")
        incoming, outgoing, connections = [], [], []
        for row in rows:
            if row.status == UserConnection.Status.ACCEPTED:
                other = row.recipient if row.requester_id == request.user.id else row.requester
                connections.append({"public_id": str(row.public_id), "user": self._user_data(other)})
            elif row.status == UserConnection.Status.PENDING:
                target = self._user_data(row.requester if row.recipient_id == request.user.id else row.recipient)
                item = {"public_id": str(row.public_id), "user": target}
                (incoming if row.recipient_id == request.user.id else outgoing).append(item)
        return Response({"incoming": incoming, "outgoing": outgoing, "connections": connections})

    def post(self, request):
        target_id = request.data.get("user_id")
        target = User.objects.filter(public_id=target_id, is_active=True).first()
        if target is None or target.pk == request.user.pk:
            raise NotFound("کاربر پیدا نشد.")
        reverse_request = UserConnection.objects.filter(
            requester=target, recipient=request.user
        ).first()
        if reverse_request and reverse_request.status == UserConnection.Status.ACCEPTED:
            raise ValidationError({"detail": "شما از قبل با این کاربر ارتباط دارید."})
        if reverse_request and reverse_request.status == UserConnection.Status.PENDING:
            raise ValidationError({"detail": "این کاربر قبلاً برایت درخواست ارتباط فرستاده است؛ درخواست دریافتی را بررسی کن."})
        connection, created = UserConnection.objects.get_or_create(
            requester=request.user, recipient=target,
            defaults={"status": UserConnection.Status.PENDING},
        )
        if not created:
            if connection.status == UserConnection.Status.ACCEPTED:
                raise ValidationError({"detail": "شما از قبل با این کاربر ارتباط دارید."})
            if connection.status == UserConnection.Status.PENDING:
                raise ValidationError({"detail": "درخواست ارتباط قبلاً ارسال شده و هنوز پاسخ داده نشده است."})
            connection.status = UserConnection.Status.PENDING
            connection.responded_at = None
            connection.save(update_fields=["status", "responded_at", "updated_at"])
        return Response({
            "public_id": str(connection.public_id),
            "status": connection.status,
            "user": self._user_data(target),
        }, status=201)


class UserConnectionRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        decision = request.data.get("decision")
        if decision not in ("accept", "reject"):
            raise ValidationError({"decision": "تصمیم باید accept یا reject باشد."})
        connection = UserConnection.objects.select_for_update().filter(
            public_id=public_id, recipient=request.user,
            status=UserConnection.Status.PENDING,
        ).first()
        if connection is None:
            raise NotFound("درخواست ارتباط پیدا نشد.")
        connection.status = (
            UserConnection.Status.ACCEPTED if decision == "accept"
            else UserConnection.Status.REJECTED
        )
        connection.responded_at = timezone.now()
        connection.save(update_fields=["status", "responded_at", "updated_at"])
        return Response({"public_id": str(connection.public_id), "status": connection.status})


class UserConnectionDeleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, public_id):
        connection = UserConnection.objects.filter(public_id=public_id).filter(
            models.Q(requester=request.user) | models.Q(recipient=request.user)
        ).first()
        if connection is None:
            raise NotFound("ارتباط پیدا نشد.")
        if connection.status == UserConnection.Status.PENDING and connection.requester_id != request.user.id:
            raise NotFound("درخواست ارتباط پیدا نشد.")
        if UserRating.objects.filter(connection=connection).exists():
            raise serializers.ValidationError({"detail": "پس از ثبت تجربه امتیازدهی، سابقه ارتباط برای حفظ اعتبار نظرها قابل حذف نیست."})
        connection.delete()
        return Response(status=204)




class UserRatingsView(APIView):
    """Read public reputation after a minimum sample; create only with an accepted connection."""
    permission_classes = [permissions.IsAuthenticated]

    def get_throttles(self):
        if self.request.method == "POST":
            return [PeerRatingThrottle()]
        return super().get_throttles()

    def get(self, request, public_id):
        subject = User.objects.filter(public_id=public_id, is_active=True).first()
        if subject is None:
            raise NotFound("پروفایل پیدا نشد.")
        if subject.pk != request.user.pk:
            if subject.profile_visibility == User.ProfileVisibility.PRIVATE:
                raise NotFound("پروفایل پیدا نشد.")
            if subject.profile_visibility == User.ProfileVisibility.FOLLOWERS and not UserConnection.objects.filter(
                status=UserConnection.Status.ACCEPTED
            ).filter(
                (models.Q(requester=subject, recipient=request.user) |
                 models.Q(requester=request.user, recipient=subject))
            ).exists():
                raise NotFound("پروفایل پیدا نشد.")
        visible = UserRating.objects.filter(subject=subject, is_hidden=False)
        count = visible.count()
        if count < 3:
            return Response({
                "rating": None, "count": count, "published": False,
                "detail": "امتیاز و نظرها پس از ثبت حداقل ۳ تجربه معتبر نمایش داده می‌شوند."
            })
        from django.db.models import Avg
        summary = visible.aggregate(average=Avg("score"))
        reviews = visible.select_related("author").order_by("-created_at")[:50]
        return Response({
            "rating": round(float(summary["average"] or 0), 2),
            "count": count,
            "published": True,
            "reviews": [{
                "public_id": str(item.public_id),
                "author": item.author.display_name or item.author.username,
                "score": item.score,
                "reason": item.reason,
                "response": item.response,
                "created_at": item.created_at,
            } for item in reviews],
        })

    @transaction.atomic
    def post(self, request, public_id):
        subject = User.objects.select_for_update().filter(public_id=public_id, is_active=True).first()
        if subject is None:
            raise NotFound("پروفایل پیدا نشد.")
        if subject.pk == request.user.pk:
            raise serializers.ValidationError({"detail": "نمی‌توانید به خودتان امتیاز بدهید."})
        try:
            score = int(request.data.get("score"))
        except (TypeError, ValueError):
            raise serializers.ValidationError({"score": "امتیاز باید عددی بین ۱ تا ۵ باشد."})
        if score < 1 or score > 5:
            raise serializers.ValidationError({"score": "امتیاز باید بین ۱ تا ۵ باشد."})
        reason = request.data.get("reason")
        if not isinstance(reason, str) or not 20 <= len(reason.strip()) <= 1000:
            raise serializers.ValidationError({"reason": "دلیل امتیازدهی را در ۲۰ تا ۱۰۰۰ نویسه توضیح دهید."})
        connection = UserConnection.objects.filter(
            status=UserConnection.Status.ACCEPTED
        ).filter(
            (models.Q(requester=request.user, recipient=subject) |
             models.Q(requester=subject, recipient=request.user))
        ).first()
        if connection is None:
            raise PermissionDenied("فقط پس از پذیرفته‌شدن ارتباط دوطرفه می‌توانید تجربه خود را ثبت کنید.")
        if UserRating.objects.filter(author=request.user, subject=subject).exists():
            raise serializers.ValidationError({"detail": "برای این شخص قبلاً امتیاز ثبت کرده‌اید."})
        rating = UserRating.objects.create(
            connection=connection, author=request.user, subject=subject,
            score=score, reason=reason.strip(),
        )
        return Response({"public_id": str(rating.public_id), "detail": "تجربه شما ثبت شد."}, status=201)


class UserRatingReplyView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        reply = request.data.get("response")
        if not isinstance(reply, str) or not 10 <= len(reply.strip()) <= 1000:
            raise serializers.ValidationError({"response": "پاسخ باید بین ۱۰ تا ۱۰۰۰ نویسه باشد."})
        rating = UserRating.objects.filter(public_id=public_id, subject=request.user, is_hidden=False).first()
        if rating is None:
            raise NotFound("نظر پیدا نشد.")
        if rating.responded_at:
            raise serializers.ValidationError({"detail": "برای این نظر قبلاً پاسخ ثبت شده است."})
        rating.response = reply.strip()
        rating.responded_at = timezone.now()
        rating.save(update_fields=["response", "responded_at", "updated_at"])
        return Response({"detail": "پاسخ شما ثبت شد."})



class UserRatingReportCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [UserRateThrottle]

    @transaction.atomic
    def post(self, request, public_id):
        rating = UserRating.objects.select_for_update().filter(public_id=public_id).first()
        if rating is None:
            raise NotFound("نظر پیدا نشد.")
        if request.user.pk == rating.author_id:
            raise ValidationError({"detail": "نویسنده نمی‌تواند نظر خودش را گزارش کند."})
        reason = request.data.get("reason")
        if not isinstance(reason, str) or not 20 <= len(reason.strip()) <= 1000:
            raise ValidationError({"reason": "دلیل گزارش باید بین ۲۰ تا ۱۰۰۰ نویسه باشد."})
        if UserRatingReport.objects.filter(rating=rating, reporter=request.user).exists():
            raise ValidationError({"detail": "برای این نظر قبلاً گزارش ثبت کرده‌اید."})
        report = UserRatingReport.objects.create(
            rating=rating, reporter=request.user, reason=reason.strip()
        )
        UserRatingModerationAudit.objects.create(
            report=report, actor=request.user,
            action=UserRatingModerationAudit.Action.REPORTED,
            metadata={"rating_public_id": str(rating.public_id)},
        )
        managers = PlatformManagerAccount.objects.filter(is_active=True).exclude(
            user=request.user
        ).select_related("user")
        Notification.objects.bulk_create([
            Notification(
                recipient=manager.user, actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="گزارش جدید درباره امتیاز کاربر",
                body="یک نظر کاربری برای بررسی و تصمیم‌گیری گزارش شده است.",
                target_type="rating_report", target_id=str(report.public_id),
            ) for manager in managers
        ])
        return Response({
            "public_id": str(report.public_id),
            "status": report.status,
            "detail": "گزارش شما برای بررسی مدیران ثبت شد.",
        }, status=201)


class UserRatingReportQueueView(APIView):
    permission_classes = [IsPlatformManager]

    def get(self, request):
        status = request.query_params.get("status", UserRatingReport.Status.PENDING)
        if status not in UserRatingReport.Status.values:
            raise ValidationError({"status": "وضعیت گزارش معتبر نیست."})
        rows = UserRatingReport.objects.filter(status=status).select_related(
            "rating", "rating__author", "rating__subject", "reporter", "reviewer"
        ).order_by("created_at")[:100]
        return Response({"results": [{
            "public_id": str(row.public_id),
            "rating_public_id": str(row.rating.public_id),
            "score": row.rating.score,
            "rating_reason": row.rating.reason,
            "rating_response": row.rating.response,
            "author": row.rating.author.display_name or row.rating.author.username,
            "subject": row.rating.subject.display_name or row.rating.subject.username,
            "reporter": row.reporter.display_name or row.reporter.username,
            "report_reason": row.reason,
            "status": row.status,
            "review_note": row.review_note,
            "created_at": row.created_at,
        } for row in rows]})



class UserRatingReportMineView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        rows = UserRatingReport.objects.filter(
            models.Q(reporter=request.user)
            | models.Q(rating__author=request.user)
            | models.Q(rating__subject=request.user)
        ).select_related("rating", "appeal").order_by("-created_at")[:100]
        results = []
        for row in rows:
            is_reporter = row.reporter_id == request.user.pk
            appeal = getattr(row, "appeal", None)
            results.append({
                "public_id": str(row.public_id),
                "rating_public_id": str(row.rating.public_id),
                "status": row.status,
                "review_note": row.review_note if is_reporter else "",
                "report_reason": row.reason if is_reporter else "",
                "created_at": row.created_at,
                "reviewed_at": row.reviewed_at,
                "my_appeal": ({
                    "public_id": str(appeal.public_id),
                    "status": appeal.status,
                    "review_note": appeal.review_note,
                } if appeal and appeal.appellant_id == request.user.pk else None),
            })
        return Response({"results": results})


class UserRatingReportReviewView(APIView):
    permission_classes = [IsPlatformManager]

    @transaction.atomic
    def patch(self, request, public_id):
        report = UserRatingReport.objects.select_for_update().select_related("rating").filter(
            public_id=public_id
        ).first()
        if report is None:
            raise NotFound("گزارش پیدا نشد.")
        if report.status != UserRatingReport.Status.PENDING:
            raise ValidationError({"detail": "این گزارش قبلاً بررسی شده است."})
        outcome = request.data.get("outcome")
        if outcome not in ("upheld", "dismissed"):
            raise ValidationError({"outcome": "نتیجه باید upheld یا dismissed باشد."})
        note = request.data.get("review_note")
        if not isinstance(note, str) or not 10 <= len(note.strip()) <= 1000:
            raise ValidationError({"review_note": "دلیل تصمیم باید بین ۱۰ تا ۱۰۰۰ نویسه باشد."})
        rating = UserRating.objects.select_for_update().get(pk=report.rating_id)
        report.status = outcome
        report.reviewer = request.user
        report.review_note = note.strip()
        report.reviewed_at = timezone.now()
        report.save(update_fields=["status", "reviewer", "review_note", "reviewed_at", "updated_at"])
        if outcome == UserRatingReport.Status.UPHELD:
            rating.is_hidden = True
            rating.save(update_fields=["is_hidden", "updated_at"])
        UserRatingModerationAudit.objects.create(
            report=report, actor=request.user,
            action=UserRatingModerationAudit.Action.REPORT_REVIEWED,
            metadata={"outcome": outcome, "review_note": note.strip()},
        )
        Notification.objects.create(
            recipient=report.reporter, actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="نتیجه بررسی گزارش نظر",
            body=("گزارش شما تأیید شد و نظر مخفی شد." if outcome == "upheld" else "گزارش شما پس از بررسی تأیید نشد."),
            target_type="rating_report", target_id=str(report.public_id),
        )
        if outcome == "upheld":
            Notification.objects.create(
                recipient=rating.author, actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="مخفی‌شدن نظر شما",
                body="نظر شما به دلیل نقض قوانین مخفی شد؛ در صورت اعتراض تا ۱۴ روز فرصت دارید.",
                target_type="rating_report", target_id=str(report.public_id),
            )
        return Response({"public_id": str(report.public_id), "status": report.status})


class UserRatingReportAppealCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        report = UserRatingReport.objects.select_for_update().select_related("rating").filter(
            public_id=public_id, status=UserRatingReport.Status.UPHELD
        ).first()
        if report is None:
            raise NotFound("گزارش قابل اعتراض پیدا نشد.")
        rating = report.rating
        if request.user.pk not in (rating.author_id, rating.subject_id):
            raise NotFound("گزارش قابل اعتراض پیدا نشد.")
        if report.reviewed_at and timezone.now() > report.reviewed_at + timedelta(days=14):
            raise ValidationError({"detail": "مهلت ۱۴ روزه اعتراض به پایان رسیده است."})
        body = request.data.get("body")
        if not isinstance(body, str) or not 20 <= len(body.strip()) <= 2000:
            raise ValidationError({"body": "شرح اعتراض باید بین ۲۰ تا ۲۰۰۰ نویسه باشد."})
        if hasattr(report, "appeal"):
            raise ValidationError({"detail": "برای این تصمیم قبلاً اعتراض ثبت شده است."})
        appeal = UserRatingReportAppeal.objects.create(
            report=report, appellant=request.user, body=body.strip()
        )
        UserRatingModerationAudit.objects.create(
            report=report, actor=request.user,
            action=UserRatingModerationAudit.Action.APPEALED,
            metadata={"appeal_public_id": str(appeal.public_id)},
        )
        managers = PlatformManagerAccount.objects.filter(is_active=True).exclude(
            user=request.user
        ).select_related("user")
        Notification.objects.bulk_create([
            Notification(
                recipient=manager.user, actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="اعتراض جدید به تصمیم امتیاز کاربر",
                body="یک اعتراض درباره مخفی‌سازی نظر برای بررسی ثبت شده است.",
                target_type="rating_report_appeal", target_id=str(appeal.public_id),
            ) for manager in managers
        ])
        return Response({"public_id": str(appeal.public_id), "status": appeal.status}, status=201)


class UserRatingReportAppealQueueView(APIView):
    permission_classes = [IsPlatformManager]

    def get(self, request):
        rows = UserRatingReportAppeal.objects.filter(
            status=UserRatingReportAppeal.Status.PENDING
        ).select_related(
            "report", "report__rating", "report__rating__author",
            "report__rating__subject", "appellant",
        ).order_by("created_at")[:100]
        return Response({"results": [{
            "public_id": str(row.public_id),
            "report_public_id": str(row.report.public_id),
            "rating_public_id": str(row.report.rating.public_id),
            "appellant": row.appellant.display_name or row.appellant.username,
            "body": row.body,
            "rating_reason": row.report.rating.reason,
            "status": row.status,
            "created_at": row.created_at,
        } for row in rows]})


class UserRatingReportAppealReviewView(APIView):
    permission_classes = [IsPlatformManager]

    @transaction.atomic
    def patch(self, request, public_id):
        appeal = UserRatingReportAppeal.objects.select_for_update().select_related(
            "report", "report__rating"
        ).filter(public_id=public_id).first()
        if appeal is None:
            raise NotFound("اعتراض پیدا نشد.")
        if appeal.status != UserRatingReportAppeal.Status.PENDING:
            raise ValidationError({"detail": "این اعتراض قبلاً بررسی شده است."})
        outcome = request.data.get("outcome")
        if outcome not in ("confirmed", "overturned"):
            raise ValidationError({"outcome": "نتیجه باید confirmed یا overturned باشد."})
        note = request.data.get("review_note")
        if not isinstance(note, str) or not 10 <= len(note.strip()) <= 1000:
            raise ValidationError({"review_note": "دلیل تصمیم باید بین ۱۰ تا ۱۰۰۰ نویسه باشد."})
        report = UserRatingReport.objects.select_for_update().get(pk=appeal.report_id)
        rating = UserRating.objects.select_for_update().get(pk=report.rating_id)
        appeal.status = outcome
        appeal.reviewer = request.user
        appeal.review_note = note.strip()
        appeal.reviewed_at = timezone.now()
        appeal.save(update_fields=["status", "reviewer", "review_note", "reviewed_at"])
        if outcome == UserRatingReportAppeal.Status.OVERTURNED:
            report.status = UserRatingReport.Status.DISMISSED
            report.save(update_fields=["status", "updated_at"])
            other_upheld = UserRatingReport.objects.filter(
                rating=rating, status=UserRatingReport.Status.UPHELD
            ).exclude(pk=report.pk).exists()
            if not other_upheld:
                rating.is_hidden = False
                rating.save(update_fields=["is_hidden", "updated_at"])
        UserRatingModerationAudit.objects.create(
            report=report, actor=request.user,
            action=UserRatingModerationAudit.Action.APPEAL_REVIEWED,
            metadata={"appeal_public_id": str(appeal.public_id), "outcome": outcome, "review_note": note.strip()},
        )
        Notification.objects.create(
            recipient=appeal.appellant, actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="نتیجه بررسی اعتراض به نظر",
            body=("اعتراض شما پذیرفته شد و مخفی‌سازی نظر لغو شد." if outcome == "overturned" else "پس از بررسی دوباره، تصمیم مخفی‌سازی تأیید شد."),
            target_type="rating_report_appeal", target_id=str(appeal.public_id),
        )
        return Response({"public_id": str(appeal.public_id), "status": appeal.status})




class PublicProfileView(APIView):
    """نمایش حداقلی پروفایل؛ اطلاعات تماس و شناسه‌های داخلی افشا نمی‌شوند."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        profile = User.objects.filter(public_id=public_id, is_active=True).first()
        if profile is None:
            raise NotFound("پروفایل پیدا نشد.")
        if profile.pk != request.user.pk:
            if profile.profile_visibility == User.ProfileVisibility.PRIVATE:
                raise NotFound("پروفایل پیدا نشد.")
            if profile.profile_visibility == User.ProfileVisibility.FOLLOWERS and not UserConnection.objects.filter(
                status=UserConnection.Status.ACCEPTED
            ).filter(
                (models.Q(requester=profile, recipient=request.user) |
                 models.Q(requester=request.user, recipient=profile))
            ).exists():
                raise NotFound("پروفایل پیدا نشد.")
        return Response({
            "public_id": str(profile.public_id),
            "username": profile.username,
            "display_name": profile.display_name or profile.username,
            "headline": profile.headline,
            "bio": profile.bio,
            "skills": profile.skills,
            "city": profile.city,
            "roles": profile.roles,
            "created_at": profile.date_joined,
            "is_me": profile.pk == request.user.pk,
        })


class CurrentUserView(generics.RetrieveUpdateAPIView):
    serializer_class = CurrentUserSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_object(self):
        return self.request.user


class UserDeviceListView(APIView):
    """Return only device records belonging to the authenticated account."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        devices = UserDevice.objects.filter(user=request.user, is_active=True).order_by("-last_seen_at")
        raw_device_id = request.headers.get("X-Device-ID", "")
        try:
            current_device_id = uuid.UUID(raw_device_id)
        except (ValueError, TypeError, AttributeError):
            current_device_id = None
        return Response({"devices": [{
            "public_id": str(device.public_id),
            "device_id": str(device.device_id),
            "device_name": device.device_name or "دستگاه ناشناس",
            "ip_address": device.ip_address,
            "user_agent": device.user_agent,
            "first_seen_at": device.first_seen_at,
            "last_seen_at": device.last_seen_at,
            "is_current": device.device_id == current_device_id,
        } for device in devices[:50]]})


class UserDeviceRevokeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        device = UserDevice.objects.select_for_update().filter(
            public_id=public_id, user=request.user, is_active=True
        ).first()
        if device is None:
            raise NotFound("دستگاه فعال متعلق به حساب شما پیدا نشد.")

        device.is_active = False
        device.save(update_fields=["is_active"])
        UserSession.objects.filter(user=request.user, device=device, is_active=True).update(
            is_active=False, revoked_at=timezone.now()
        )

        revoked_sessions = 0
        for outstanding in OutstandingToken.objects.filter(user=request.user, expires_at__gt=timezone.now()):
            try:
                token = RefreshToken(outstanding.token)
            except (TokenError, ValueError, TypeError):
                continue
            if str(token.get("device_id", "")) != str(device.device_id):
                continue
            _, created = BlacklistedToken.objects.get_or_create(token=outstanding)
            revoked_sessions += int(created)

        record_security_event(
            request, SecurityAuditEvent.EventType.DEVICE_REVOKED,
            user=request.user,
            details={"device_id": str(device.device_id), "revoked_sessions": revoked_sessions},
        )
        return Response({
            "detail": "دستگاه غیرفعال شد و نشست‌های تمدید مرتبط با آن باطل شدند.",
            "revoked_sessions": revoked_sessions,
        })


class PasswordChangeView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [PasswordChangeThrottle]

    @transaction.atomic
    def post(self, request):
        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")
        if not isinstance(old_password, str) or not isinstance(new_password, str):
            raise ValidationError({"detail": "رمز فعلی و رمز جدید الزامی هستند."})
        user = User.objects.select_for_update().get(pk=request.user.pk)
        if not user.check_password(old_password):
            raise ValidationError({"old_password": "رمز عبور فعلی صحیح نیست."})
        try:
            password_validation.validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise ValidationError({"new_password": list(exc.messages)})

        user.set_password(new_password)
        user.auth_token_version += 1
        user.save(update_fields=["password", "auth_token_version"])
        for outstanding in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=outstanding)
        UserDevice.objects.filter(user=user, is_active=True).update(is_active=False)
        UserSession.objects.filter(user=user, is_active=True).update(
            is_active=False, revoked_at=timezone.now()
        )

        record_security_event(
            request, SecurityAuditEvent.EventType.PASSWORD_CHANGED,
            user=user, details={"revoked_all_sessions": True},
        )
        from apps.notifications.models import Notification
        Notification.objects.create(
            recipient=user,
            notification_type=Notification.Type.SYSTEM,
            title="رمز عبور تغییر کرد",
            body="رمز عبور حساب شما تغییر کرد و همه نشست‌ها و دستگاه‌های ثبت‌شده قبلی غیرفعال شدند. اگر این کار را شما انجام نداده‌اید، فوراً با پشتیبانی تماس بگیرید.",
            target_type="security_password",
            target_id=str(user.public_id),
        )
        return Response({"detail": "رمز عبور تغییر کرد؛ برای ورود دوباره از رمز جدید استفاده کنید."})
