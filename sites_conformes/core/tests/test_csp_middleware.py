from django.conf import settings
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.utils.csp import CSP

from sites_conformes.core.middleware import FrontOfficeCSPMiddleware
from sites_conformes.dashboard.tests.test_disable_local_login import load_settings

HEADER = "Content-Security-Policy-Report-Only"
ENFORCED_HEADER = "Content-Security-Policy"


class FrontOfficeCSPMiddlewareTestCase(SimpleTestCase):
    def run_middleware(self, path="/"):
        middleware = FrontOfficeCSPMiddleware(lambda request: HttpResponse())
        return middleware(RequestFactory().get(path))

    @override_settings(SECURE_CSP_REPORT_ONLY={})
    def test_no_header_by_default(self):
        self.assertNotIn(HEADER, self.run_middleware().headers)

    @override_settings(SECURE_CSP_REPORT_ONLY={"default-src": [CSP.SELF]})
    def test_header_is_sent_on_the_public_site_only(self):
        self.assertEqual(self.run_middleware().headers[HEADER], "default-src 'self'")
        self.assertNotIn(HEADER, self.run_middleware(f"/{settings.WAGTAILADMIN_PATH}login/").headers)


class CSPResponseTestCase(TestCase):
    @override_settings(SECURE_CSP_REPORT_ONLY={"default-src": [CSP.SELF]})
    def test_enforced_frame_ancestors_is_kept(self):
        response = self.client.get("/robots.txt")

        self.assertEqual(response.headers[HEADER], "default-src 'self'")
        self.assertEqual(response.headers[ENFORCED_HEADER], "frame-ancestors 'self'")

    @override_settings(SECURE_CSP={"default-src": [CSP.SELF]})
    def test_enforced_policy_is_merged_with_frame_ancestors(self):
        response = self.client.get("/robots.txt")

        self.assertEqual(response.headers[ENFORCED_HEADER], "default-src 'self'; frame-ancestors 'self'")
        self.assertNotIn(HEADER, response.headers)


class CSPSettingsTestCase(SimpleTestCase):
    def test_disabled_by_default(self):
        loaded_settings = load_settings(SF_CSP_MODE="off")

        self.assertNotIn("SECURE_CSP", loaded_settings)
        self.assertNotIn("SECURE_CSP_REPORT_ONLY", loaded_settings)

    def test_report_only_mode(self):
        loaded_settings = load_settings(SF_CSP_MODE="report-only")

        self.assertNotIn("SECURE_CSP", loaded_settings)
        self.assertEqual(loaded_settings["SECURE_CSP_REPORT_ONLY"]["default-src"], [CSP.SELF])

    def test_enforce_mode(self):
        loaded_settings = load_settings(SF_CSP_MODE="enforce")

        self.assertNotIn("SECURE_CSP_REPORT_ONLY", loaded_settings)
        self.assertEqual(loaded_settings["SECURE_CSP"]["default-src"], [CSP.SELF])

    def test_unknown_mode_is_refused(self):
        with self.assertRaisesMessage(ValueError, "SF_CSP_MODE"):
            load_settings(SF_CSP_MODE="enforced")

    def test_policy(self):
        policy = load_settings(
            SF_CSP_MODE="report-only",
            SF_CSP_REPORT_URI="https://sentry.example.com/report",
            SF_CSP_SCRIPT_ORIGINS="https://stats.example.com, https://other.example.com",
            PROCONNECT_ACTIVATED="True",
            PROCONNECT_DOMAIN="proconnect.example.com",
        )["SECURE_CSP_REPORT_ONLY"]

        origins = [CSP.SELF, "https://stats.example.com", "https://other.example.com"]
        self.assertEqual(policy["script-src"], origins)
        self.assertEqual(policy["connect-src"], origins)
        self.assertEqual(policy["form-action"], [CSP.SELF, "https://proconnect.example.com"])
        self.assertEqual(policy["report-uri"], ["https://sentry.example.com/report"])

    def test_report_uri_is_optional(self):
        policy = load_settings(SF_CSP_MODE="report-only", SF_CSP_REPORT_URI="", SF_CSP_SCRIPT_ORIGINS="")[
            "SECURE_CSP_REPORT_ONLY"
        ]

        self.assertNotIn("report-uri", policy)
        self.assertEqual(policy["script-src"], [CSP.SELF])
