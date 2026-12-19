from django.urls import path
from .views import (
    CurrentUserView, RegisterView, PasswordResetRequestView, PasswordResetConfirmView,
    PhoneVerificationSendView, PhoneVerificationConfirmView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="account-register"),
    path("password/reset/", PasswordResetRequestView.as_view(), name="password-reset-request"),
    path("password/reset/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
    path("phone/send-code/", PhoneVerificationSendView.as_view(), name="phone-send-code"),
    path("phone/verify/", PhoneVerificationConfirmView.as_view(), name="phone-verify"),
    path("me/", CurrentUserView.as_view(), name="current-user"),
]
