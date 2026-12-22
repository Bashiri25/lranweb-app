from django.contrib import admin
from django.urls import path, include
from apps.accounts.token_views import SessionTokenRefreshView
from apps.accounts.views import StandardUserTokenObtainPairView
from apps.core.views import GlobalSearchView
from apps.organization.views import organization_dashboard

urlpatterns = [
    path("admin/organization-dashboard/", organization_dashboard, name="organization-dashboard"),
    path("admin/", admin.site.urls),
    path("api/v1/health/", include("apps.core.urls")),
    path("api/v1/search/", GlobalSearchView.as_view(), name="global-search"),
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/ideas/", include("apps.ideas.urls")),
    path("api/v1/teams/", include("apps.teams.urls")),
    path("api/v1/experts/", include("apps.experts.urls")),
    path("api/v1/marketplace/", include("apps.marketplace.urls")),
    path("api/v1/workspace/", include("apps.workspace.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/documents/", include("apps.documents.urls")),
    path("api/v1/messaging/", include("apps.messaging.urls")),
    path("api/v1/calendar/", include("apps.calendar.urls")),
    path("api/v1/organization/", include("apps.organization.urls")),
    path("api/v1/ai/", include("apps.ai_gateway.urls")),
    path("api/v1/investments/", include("apps.investments.urls")),
    path("api/v1/agreements/", include("apps.legal.urls")),
    path("api/v1/auth/token/", StandardUserTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/auth/token/refresh/", SessionTokenRefreshView.as_view(), name="token_refresh"),
]
