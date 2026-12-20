from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings

from config.security_middleware import SecurityHeadersMiddleware


class SecurityHeadersMiddlewareTests(SimpleTestCase):
    def _response(self, path="/api/v1/health/"):
        request = RequestFactory().get(path)
        response = SecurityHeadersMiddleware(
            lambda _request: HttpResponse("<html><script>alert('x')</script></html>")
        )(request)
        return request, response

    def test_security_headers_and_strict_script_policy_are_added(self):
        _, response = self._response()
        policy = response["Content-Security-Policy"]

        self.assertEqual(response["X-Download-Options"], "noopen")
        self.assertEqual(response["Cross-Origin-Resource-Policy"], "same-origin")
        self.assertEqual(response["X-Permitted-Cross-Domain-Policies"], "none")
        self.assertIn("frame-ancestors 'none'", policy)
        self.assertIn("object-src 'none'", policy)
        self.assertIn("camera=()", response["Permissions-Policy"])
        self.assertIn("script-src 'self';", policy)
        self.assertNotIn("'unsafe-inline'", policy)

    @override_settings(DEBUG=False)
    def test_production_csp_upgrades_insecure_requests(self):
        _, response = self._response()
        self.assertIn(
            "upgrade-insecure-requests",
            response["Content-Security-Policy"],
        )

    def test_admin_inline_script_exception_is_path_scoped(self):
        _, admin_response = self._response("/admin/")
        _, api_response = self._response("/api/v1/health/")

        self.assertIn(
            "script-src 'self' 'unsafe-inline';",
            admin_response["Content-Security-Policy"],
        )
        self.assertNotIn(
            "'unsafe-inline'",
            api_response["Content-Security-Policy"],
        )
