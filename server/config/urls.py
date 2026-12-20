from django.contrib import admin
from types import MethodType
from django.urls import path, include
from apps.accounts.views import ThrottledTokenObtainPairView, ThrottledTokenRefreshView

def _superuser_admin_permission(self, request):
    return bool(request.user and request.user.is_active and request.user.is_superuser)


# The built-in admin is reserved for explicitly provisioned superuser accounts.
admin.site.has_permission = MethodType(_superuser_admin_permission, admin.site)

urlpatterns = [
    path("api/v1/extensions/", include("apps.extensions.urls")),
    path("api/v1/events/", include("apps.eventbus.urls")),
    path("api/v1/calendar/", include("apps.calendar.urls")),
    path("admin/", admin.site.urls),
    path("api/v1/health/", include("apps.core.urls")),
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/ideas/", include("apps.ideas.urls")),
    path("api/v1/teams/", include("apps.teams.urls")),
    path("api/v1/experts/", include("apps.experts.urls")),
    path("api/v1/marketplace/", include("apps.marketplace.urls")),
    path("api/v1/commercial/", include("apps.commercial.urls")),
    path("api/v1/workspace/", include("apps.workspace.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/documents/", include("apps.documents.urls")),
    path("api/v1/messaging/", include("apps.messaging.urls")),
    path("api/v1/support/", include("apps.support.urls")),
    path("api/v1/ai/", include("apps.ai_gateway.urls")),
    path("api/v1/investments/", include("apps.investments.urls")),
    path("api/v1/agreements/", include("apps.legal.urls")),
    path("api/v1/auth/token/", ThrottledTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/auth/token/refresh/", ThrottledTokenRefreshView.as_view(), name="token_refresh"),
]
