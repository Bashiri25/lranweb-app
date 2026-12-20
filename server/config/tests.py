from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings

from config.security_middleware import SecurityHeadersMiddleware


class SecurityHeadersMiddlewareTests(SimpleTestCase):
    def test_security_headers_are_added_to_responses(self):
        request = RequestFactory().get("/api/v1/health/")
        middleware = SecurityHeadersMiddleware(lambda request: HttpResponse("ok"))
        response = middleware(request)

        self.assertEqual(response["X-Download-Options"], "noopen")
        self.assertEqual(response["Cross-Origin-Resource-Policy"], "same-origin")
        self.assertEqual(response["X-Permitted-Cross-Domain-Policies"], "none")
        self.assertIn("frame-ancestors 'none'", response["Content-Security-Policy"])
        self.assertIn("object-src 'none'", response["Content-Security-Policy"])
        self.assertIn("camera=()", response["Permissions-Policy"])

    @override_settings(DEBUG=False)
    def test_production_csp_upgrades_insecure_requests(self):
        request = RequestFactory().get("/api/v1/health/")
        middleware = SecurityHeadersMiddleware(lambda request: HttpResponse("ok"))
        response = middleware(request)
        self.assertIn("upgrade-insecure-requests", response["Content-Security-Policy"])

    def test_application_routes_do_not_allow_inline_scripts(self):
        request = RequestFactory().get("/api/v1/profile/")
        middleware = SecurityHeadersMiddleware(lambda request: HttpResponse("ok"))
        response = middleware(request)
        policy = response["Content-Security-Policy"].split("script-src", 1)[1]
        self.assertNotIn("'unsafe-inline'", policy)
        self.assertIn("script-src 'self'", response["Content-Security-Policy"])

    def test_inline_script_exception_is_limited_to_admin(self):
        request = RequestFactory().get("/admin/")
        middleware = SecurityHeadersMiddleware(lambda request: HttpResponse("ok"))
        response = middleware(request)
        policy = response["Content-Security-Policy"].split("script-src", 1)[1]
        self.assertIn("'unsafe-inline'", policy)
