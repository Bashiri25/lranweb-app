from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings

from config.security_middleware import SecurityHeadersMiddleware


class SecurityHeadersMiddlewareTests(SimpleTestCase):
    def _response(self, path="/api/v1/health/"):
        request = RequestFactory().get(path)
        response = SecurityHeadersMiddleware(
            lambda _request: HttpResponse("<html><script type='text/javascript'>alert('x')</script></html>")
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

    def test_authentication_responses_are_never_cached(self):
        _, response = self._response("/api/v1/auth/token/")
        self.assertEqual(response["Cache-Control"], "no-store, private")
        self.assertEqual(response["Pragma"], "no-cache")

    def test_html_inline_scripts_receive_a_nonce_and_policy_has_no_unsafe_inline(self):
        request, response = self._response("/admin/")
        nonce = request.csp_nonce
        policy = response["Content-Security-Policy"]

        self.assertIn(f"nonce-{nonce}", policy)
        self.assertIn(f'<script nonce="{nonce}" type=', response.content.decode())
        self.assertNotIn("'unsafe-inline'", policy)
