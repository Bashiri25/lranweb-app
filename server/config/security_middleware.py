import re
import secrets

from django.conf import settings


_SCRIPT_TAG = re.compile(rb"<script(?=[\s>])", re.IGNORECASE)


class SecurityHeadersMiddleware:
    """Apply browser security headers and a per-response nonce-based CSP."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        nonce = secrets.token_urlsafe(18)
        request.csp_nonce = nonce
        response = self.get_response(request)

        content_type = response.get("Content-Type", "")
        if content_type.startswith("text/html") and not response.streaming:
            nonce_attribute = f'<script nonce="{nonce}"'.encode("ascii")
            response.content = _SCRIPT_TAG.sub(nonce_attribute, response.content)

        response["Content-Security-Policy"] = (
            "default-src 'self'; "
            "base-uri 'self'; "
            "object-src 'none'; "
            "frame-ancestors 'none'; "
            "form-action 'self'; "
            "img-src 'self' data:; "
            "font-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; "
            f"script-src 'self' 'nonce-{nonce}'; "
            "connect-src 'self'; "
            + ("" if settings.DEBUG else "upgrade-insecure-requests")
        )
        response["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
        )
        response["Cross-Origin-Resource-Policy"] = "same-origin"
        response["X-Permitted-Cross-Domain-Policies"] = "none"
        response["X-Download-Options"] = "noopen"
        if request.path.startswith((
            "/api/v1/auth/",
            "/api/v1/accounts/login/",
            "/api/v1/accounts/password/",
            "/api/v1/accounts/phone/",
        )):
            response["Cache-Control"] = "no-store, private"
            response["Pragma"] = "no-cache"
        return response
