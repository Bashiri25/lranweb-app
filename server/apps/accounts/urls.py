from django.urls import path
from .views import (
    CurrentUserView, RegisterView, PasswordResetRequestView, PasswordResetConfirmView,
    PlatformAdminPasswordLoginView, PlatformAdminPasswordLoginConfirmView,
    PhoneVerificationSendView, PhoneVerificationConfirmView, LoginOTPRequestView,
    LoginOTPConfirmView, LogoutView, LogoutAllView, SessionListView, SessionRevokeView,
)

urlpatterns = [
    path("platform-admin/login/", PlatformAdminPasswordLoginView.as_view(), name="platform-admin-login"),
    path("platform-admin/login/confirm/", PlatformAdminPasswordLoginConfirmView.as_view(), name="platform-admin-login-confirm"),
    path("register/", RegisterView.as_view(), name="account-register"),
    path("password/reset/", PasswordResetRequestView.as_view(), name="password-reset-request"),
    path("password/reset/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
    path("phone/send-code/", PhoneVerificationSendView.as_view(), name="phone-send-code"),
    path("phone/verify/", PhoneVerificationConfirmView.as_view(), name="phone-verify"),
    path("login/otp/request/", LoginOTPRequestView.as_view(), name="login-otp-request"),
    path("login/otp/confirm/", LoginOTPConfirmView.as_view(), name="login-otp-confirm"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("logout-all/", LogoutAllView.as_view(), name="logout-all"),
    path("sessions/", SessionListView.as_view(), name="session-list"),
    path("sessions/<str:jti>/revoke/", SessionRevokeView.as_view(), name="session-revoke"),
    path("me/", CurrentUserView.as_view(), name="current-user"),
]
