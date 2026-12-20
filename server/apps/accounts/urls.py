from django.urls import path
from .views import (
    CurrentUserView, PublicProfileView, UserRatingsView, UserRatingReplyView, UserConnectionsView, UserConnectionRespondView, UserConnectionDeleteView, RegisterView, PasswordResetRequestView, PasswordResetConfirmView,
    PhoneVerificationSendView, PhoneVerificationConfirmView, LoginOTPRequestView,
    LoginOTPConfirmView, LogoutView, LogoutAllView, SessionListView, SessionRevokeView,
    GoogleLoginView, GoogleIdentityLinkView, UserDeviceListView, UserDeviceRevokeView, PasswordChangeView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="account-register"),
    path("password/reset/", PasswordResetRequestView.as_view(), name="password-reset-request"),
    path("password/reset/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
    path("password/change/", PasswordChangeView.as_view(), name="password-change"),
    path("phone/send-code/", PhoneVerificationSendView.as_view(), name="phone-send-code"),
    path("phone/verify/", PhoneVerificationConfirmView.as_view(), name="phone-verify"),
    path("login/otp/request/", LoginOTPRequestView.as_view(), name="login-otp-request"),
    path("login/otp/confirm/", LoginOTPConfirmView.as_view(), name="login-otp-confirm"),
    path("login/google/", GoogleLoginView.as_view(), name="google-login"),
    path("login/google/link/", GoogleIdentityLinkView.as_view(), name="google-identity-link"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("logout-all/", LogoutAllView.as_view(), name="logout-all"),
    path("sessions/", SessionListView.as_view(), name="session-list"),
    path("devices/", UserDeviceListView.as_view(), name="user-device-list"),
    path("devices/<uuid:public_id>/revoke/", UserDeviceRevokeView.as_view(), name="user-device-revoke"),
    path("sessions/<str:jti>/revoke/", SessionRevokeView.as_view(), name="session-revoke"),
    path("me/", CurrentUserView.as_view(), name="current-user"),
    path("profiles/<uuid:public_id>/", PublicProfileView.as_view(), name="public-profile"),
    path("profiles/<uuid:public_id>/ratings/", UserRatingsView.as_view(), name="user-ratings"),
    path("ratings/<uuid:public_id>/reply/", UserRatingReplyView.as_view(), name="user-rating-reply"),
    path("connections/", UserConnectionsView.as_view(), name="user-connections"),
    path("connections/<uuid:public_id>/respond/", UserConnectionRespondView.as_view(), name="user-connection-respond"),
    path("connections/<uuid:public_id>/", UserConnectionDeleteView.as_view(), name="user-connection-delete"),
]
