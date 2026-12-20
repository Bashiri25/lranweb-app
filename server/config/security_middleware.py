from django.conf import settings


class SecurityHeadersMiddleware:
    """Add browser security headers with a strict policy for application/API routes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # Django admin currently relies on inline scripts. Keep that exception
        # isolated to the admin path; never grant it to user-facing/API routes.
        script_policy = (
            "script-src 'self' 'unsafe-inline';"
            if request.path.startswith("/admin/")
            else "script-src 'self';"
        )
        response["Content-Security-Policy"] = (
            "default-src 'self'; "
            "base-uri 'self'; "
            "object-src 'none'; "
            "frame-ancestors 'none'; "
            "form-action 'self'; "
            "img-src 'self' data:; "
            "font-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; "
            + script_policy + " "
            "connect-src 'self'; "
            + ("" if settings.DEBUG else "upgrade-insecure-requests")
        )
        response["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
        )
        response["Cross-Origin-Resource-Policy"] = "same-origin"
        response["X-Permitted-Cross-Domain-Policies"] = "none"
        response["X-Download-Options"] = "noopen"
        return response
