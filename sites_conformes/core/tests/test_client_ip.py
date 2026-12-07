from axes.utils import reset
from django.contrib.auth import get_user_model
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from sites_conformes.core.utils import get_client_ip

PROXY_IP = "10.0.0.1"


class GetClientIpTestCase(SimpleTestCase):
    def get_ip(self, forwarded_for=None):
        headers = {"REMOTE_ADDR": PROXY_IP}
        if forwarded_for is not None:
            headers["HTTP_X_FORWARDED_FOR"] = forwarded_for
        return get_client_ip(RequestFactory().get("/", **headers))

    @override_settings(SF_TRUSTED_PROXY_COUNT=0)
    def test_no_trusted_proxy_ignores_forwarded_for(self):
        self.assertEqual(self.get_ip("1.2.3.4"), PROXY_IP)

    @override_settings(SF_TRUSTED_PROXY_COUNT=1)
    def test_one_proxy_uses_last_entry(self):
        self.assertEqual(self.get_ip("1.2.3.4"), "1.2.3.4")

    @override_settings(SF_TRUSTED_PROXY_COUNT=1)
    def test_spoofed_entries_are_ignored(self):
        self.assertEqual(self.get_ip("6.6.6.6, 1.2.3.4"), "1.2.3.4")

    @override_settings(SF_TRUSTED_PROXY_COUNT=2)
    def test_two_proxies(self):
        self.assertEqual(self.get_ip("6.6.6.6, 1.2.3.4, 172.16.0.1"), "1.2.3.4")

    @override_settings(SF_TRUSTED_PROXY_COUNT=1)
    def test_missing_header_falls_back_to_remote_addr(self):
        self.assertEqual(self.get_ip(), PROXY_IP)

    @override_settings(SF_TRUSTED_PROXY_COUNT=2)
    def test_short_header_falls_back_to_remote_addr(self):
        self.assertEqual(self.get_ip("1.2.3.4"), PROXY_IP)


@override_settings(SF_TRUSTED_PROXY_COUNT=1, AXES_ENABLED=True, AXES_FAILURE_LIMIT=3)
class AxesBehindProxyTestCase(TestCase):
    password = "a-very-long-test-password"  # nosec B105

    def setUp(self):
        reset()
        get_user_model().objects.create_superuser("admin", "admin@example.com", self.password)
        self.url = reverse("wagtailadmin_login")

    def login(self, client_ip, password):
        return self.client.post(
            self.url,
            {"username": "admin", "password": password},
            REMOTE_ADDR=PROXY_IP,
            HTTP_X_FORWARDED_FOR=client_ip,
        )

    def test_lockout_of_one_client_does_not_affect_another(self):
        for _ in range(3):
            self.login("1.1.1.1", "wrong-password")

        self.assertEqual(self.login("1.1.1.1", self.password).status_code, 429)

        self.client.logout()
        response = self.login("2.2.2.2", self.password)
        self.assertEqual(response.status_code, 302)
