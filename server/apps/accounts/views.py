import hashlib
import hmac
import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from rest_framework import generics, permissions, serializers
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.views import APIView
from .models import PhoneVerification
from .serializers import CurrentUserSerializer, RegistrationSerializer
from .sms import send_verification_code

User = get_user_model()

class RegistrationThrottle(AnonRateThrottle):
    scope = "registration"

class PasswordResetRequestThrottle(AnonRateThrottle):
    scope = "password_reset"

class PhoneSendThrottle(UserRateThrottle):
    scope = "phone_send"

class PhoneVerifyThrottle(UserRateThrottle):
    scope = "phone_verify"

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
            users = User.objects.filter(email__iexact=email, is_active=True).exclude(email="")
            for user in users:
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                reset_url = f"{settings.PASSWORD_RESET_FRONTEND_URL}?uid={uid}&token={token}"
                send_mail(
                    subject="بازیابی رمز عبور ایده‌آفرین",
                    message=f"برای انتخاب رمز جدید، این پیوند را باز کنید:\n{reset_url}\nاگر این درخواست از طرف شما نبوده، این پیام را نادیده بگیرید.",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
        return Response({"detail": "اگر حساب فعالی با این ایمیل وجود داشته باشد، راهنمای بازیابی ارسال می‌شود."})

class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetRequestThrottle]

    def post(self, request):
        uid, token, new_password = (request.data.get("uid"), request.data.get("token"), request.data.get("new_password"))
        if not all(isinstance(value, str) and value for value in (uid, token, new_password)):
            raise serializers.ValidationError({"detail": "اطلاعات بازیابی کامل نیست."})
        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id, is_active=True)
        except (ValueError, TypeError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError({"detail": "پیوند بازیابی معتبر نیست یا منقضی شده است."})
        if not default_token_generator.check_token(user, token):
            raise serializers.ValidationError({"detail": "پیوند بازیابی معتبر نیست یا منقضی شده است."})
        try:
            password_validation.validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)})
        user.set_password(new_password)
        user.save(update_fields=["password"])
        return Response({"detail": "رمز عبور با موفقیت تغییر کرد."})

class PhoneVerificationSendView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [PhoneSendThrottle]

    def post(self, request):
        phone = request.data.get("phone_number") or request.user.phone_number
        if not isinstance(phone, str) or not phone:
            raise serializers.ValidationError({"phone_number": "شماره موبایل را وارد کنید."})
        # شماره باید به حساب فعلی تعلق بگیرد؛ تغییر شماره مسیر جداگانه می‌خواهد.
        if request.user.phone_number and phone != request.user.phone_number:
            raise serializers.ValidationError({"phone_number": "ابتدا شماره را در پروفایل ثبت کنید."})
        if User.objects.filter(phone_number=phone).exclude(pk=request.user.pk).exists():
            raise serializers.ValidationError({"phone_number": "این شماره قبلاً برای حساب دیگری ثبت شده است."})
        from .models import phone_validator
        try:
            phone_validator(phone)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"phone_number": list(exc.messages)})
        now = timezone.now()
        recent = PhoneVerification.objects.filter(user=request.user, created_at__gte=now-timedelta(minutes=10)).count()
        if recent >= 3:
            return Response({"detail": "تعداد درخواست‌ها بیش از حد مجاز است. بعداً تلاش کنید."}, status=429)
        code = f"{secrets.randbelow(1_000_000):06d}"
        verification = PhoneVerification.objects.create(
            user=request.user, code_digest=_phone_digest(code), expires_at=now+timedelta(minutes=3)
        )
        try:
            send_verification_code(phone, code)
        except Exception:
            verification.delete()
            raise
        return Response({"detail": "کد تأیید ارسال شد؛ اعتبار آن ۳ دقیقه است."}, status=200)

class PhoneVerificationConfirmView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [PhoneVerifyThrottle]

    def post(self, request):
        code = request.data.get("code")
        if not isinstance(code, str) or len(code) != 6 or not code.isdigit():
            raise serializers.ValidationError({"code": "کد باید یک عدد شش‌رقمی باشد."})
        verification = PhoneVerification.objects.filter(
            user=request.user, consumed_at__isnull=True, expires_at__gt=timezone.now()
        ).first()
        if not verification:
            raise serializers.ValidationError({"detail": "کد معتبر یا فعالی پیدا نشد."})
        if verification.attempts >= 5:
            raise serializers.ValidationError({"detail": "تعداد تلاش‌های مجاز تمام شده است."})
        verification.attempts += 1
        verification.save(update_fields=["attempts"])
        if not hmac.compare_digest(verification.code_digest, _phone_digest(code)):
            raise serializers.ValidationError({"code": "کد واردشده صحیح نیست."})
        verification.consumed_at = timezone.now()
        verification.save(update_fields=["consumed_at"])
        request.user.phone_number = request.user.phone_number or request.data.get("phone_number")
        request.user.phone_verified = True
        request.user.save(update_fields=["phone_number", "phone_verified", "updated_at"])
        return Response({"detail": "شماره موبایل با موفقیت تأیید شد."})

class CurrentUserView(generics.RetrieveUpdateAPIView):
    serializer_class = CurrentUserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
