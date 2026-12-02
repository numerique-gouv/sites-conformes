from django.test import TestCase, override_settings


class SecurityHeadersTestCase(TestCase):
    url = "/robots.txt"

    def test_default_headers(self):
        response = self.client.get(self.url, secure=True)

        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "SAMEORIGIN")
        self.assertEqual(response.headers["Referrer-Policy"], "strict-origin-when-cross-origin")

    @override_settings(SECURE_HSTS_SECONDS=0)
    def test_hsts_is_not_sent_when_disabled(self):
        response = self.client.get(self.url, secure=True)

        self.assertNotIn("Strict-Transport-Security", response.headers)

    @override_settings(SECURE_HSTS_SECONDS=3600, SECURE_HSTS_INCLUDE_SUBDOMAINS=False)
    def test_hsts_is_sent_over_https_only(self):
        response = self.client.get(self.url, secure=True)
        self.assertEqual(response.headers["Strict-Transport-Security"], "max-age=3600")

        response = self.client.get(self.url)
        self.assertNotIn("Strict-Transport-Security", response.headers)

    @override_settings(SECURE_HSTS_SECONDS=3600, SECURE_HSTS_INCLUDE_SUBDOMAINS=True)
    def test_hsts_can_include_subdomains(self):
        response = self.client.get(self.url, secure=True)

        self.assertEqual(response.headers["Strict-Transport-Security"], "max-age=3600; includeSubDomains")
