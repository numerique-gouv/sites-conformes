from datetime import timedelta

from axes.models import AccessAttempt
from django.contrib.auth import authenticate, get_user_model
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

User = get_user_model()


@override_settings(AXES_ENABLED=True, AXES_FAILURE_LIMIT=3)
class LoginThrottlingTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("test", "test@test.test", "pass")
        self.other_user = User.objects.create_superuser("other", "other@test.test", "pass")
        self.login_url = reverse("wagtailadmin_login")

    def post_login(self, username="test", password="wrong"):
        return self.client.post(self.login_url, {"username": username, "password": password})

    def lock_account(self):
        for _attempt in range(3):
            response = self.post_login()
        return response

    def test_failures_below_the_limit_do_not_lock_the_account(self):
        for _attempt in range(2):
            self.assertEqual(self.post_login().status_code, 200)

        self.post_login(password="pass")

        self.assertEqual(self.client.session.get("_auth_user_id"), str(self.user.pk))

    def test_account_is_locked_after_too_many_failures(self):
        response = self.lock_account()

        self.assertEqual(response.status_code, 429)
        self.assertTemplateUsed(response, "sites_conformes_admin/login_locked.html")

        # Even the right password is refused
        response = self.post_login(password="pass")

        self.assertEqual(response.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_rotating_addresses_and_user_agents_does_not_bypass_the_limit(self):
        for attempt in range(3):
            response = self.client.post(
                self.login_url,
                {"username": "test", "password": "wrong"},
                REMOTE_ADDR=f"192.0.2.{attempt}",
                HTTP_USER_AGENT=f"agent-{attempt}",
            )

        self.assertEqual(response.status_code, 429)

    def test_unknown_username_gets_the_same_answer(self):
        for _attempt in range(3):
            response = self.post_login(username="unknown")

        self.assertEqual(response.status_code, 429)

    def test_other_accounts_from_the_same_address_are_not_locked(self):
        self.lock_account()

        self.post_login(username="other", password="pass")

        self.assertEqual(self.client.session.get("_auth_user_id"), str(self.other_user.pk))

    def test_success_resets_the_counter(self):
        for _attempt in range(2):
            self.post_login()
        self.post_login(password="pass")

        self.assertFalse(AccessAttempt.objects.filter(username="test").exists())

    def test_account_is_unlocked_after_the_cool_off(self):
        self.lock_account()
        AccessAttempt.objects.update(attempt_time=timezone.now() - timedelta(days=1))

        self.post_login(password="pass")

        self.assertEqual(self.client.session.get("_auth_user_id"), str(self.user.pk))

    def test_passwords_are_not_stored(self):
        self.post_login(password="not-the-right-one")

        attempt = AccessAttempt.objects.get()
        self.assertNotIn("not-the-right-one", attempt.post_data)

    def test_logins_without_username_are_never_locked(self):
        """ProConnect calls authenticate() without any username"""
        request = RequestFactory().get("/oidc/callback/")
        for _attempt in range(5):
            authenticate(request, nonce="nonce", code_verifier="verifier")

        self.assertFalse(AccessAttempt.objects.exists())
        self.assertFalse(getattr(request, "axes_locked_out", False))

    @override_settings(AXES_ENABLED=False)
    def test_throttling_can_be_disabled(self):
        self.lock_account()

        self.post_login(password="pass")

        self.assertEqual(self.client.session.get("_auth_user_id"), str(self.user.pk))
