import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

User = get_user_model()

LOGGER = "sites_conformes.security"


class SecurityLogTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("test", "test@test.test", "pass")
        self.login_url = reverse("wagtailadmin_login")

    def post_login(self, username="test", password="pass", **extra):
        return self.client.post(self.login_url, {"username": username, "password": password}, **extra)

    def test_login_is_logged(self):
        with self.assertLogs(LOGGER, "INFO") as logs:
            self.post_login()

        self.assertEqual(len(logs.output), 1)
        self.assertIn(f"event=login user={self.user.pk} ip=127.0.0.1", logs.output[0])

    def test_logout_is_logged(self):
        self.client.force_login(self.user)

        with self.assertLogs(LOGGER, "INFO") as logs:
            self.client.post(reverse("wagtailadmin_logout"))

        self.assertIn(f"event=logout user={self.user.pk}", logs.output[0])

    def test_failed_login_is_logged_without_the_credentials(self):
        with self.assertLogs(LOGGER, "WARNING") as logs:
            self.post_login(password="wrong-password")
            self.post_login(username="typed-in-the-wrong-field")

        self.assertIn(f"event=login_failed user={self.user.pk}", logs.output[0])
        self.assertIn("event=login_failed user=unknown", logs.output[1])
        output = "".join(logs.output)
        self.assertNotIn("wrong-password", output)
        self.assertNotIn("typed-in-the-wrong-field", output)

    def test_forwarded_for_cannot_forge_a_log_entry(self):
        with self.assertLogs(LOGGER, "WARNING") as logs:
            self.post_login(password="wrong", HTTP_X_FORWARDED_FOR="192.0.2.1\nevent=login user=1" + "x" * 1000)

        self.assertNotIn("\n", logs.output[0])
        self.assertLess(len(logs.output[0]), 400)

    def test_admin_actions_are_logged(self):
        self.client.force_login(self.user)

        with self.assertLogs(LOGGER, "INFO") as logs:
            response = self.client.post(
                reverse("wagtailusers_users:add"),
                {
                    "username": "agent",
                    "email": "agent@test.gouv.fr",
                    "first_name": "Agent",
                    "last_name": "Public",
                    "password1": "Un-mot-de-passe-solide-42",
                    "password2": "Un-mot-de-passe-solide-42",
                },
            )

        self.assertEqual(response.status_code, 302)
        agent = User.objects.get(username="agent")
        self.assertIn(
            f"event=admin_action action=wagtail.create model=auth.user object='{agent.pk}' user={self.user.pk}",
            logs.output[0],
        )

    def test_group_changes_are_logged(self):
        self.client.force_login(self.user)
        group = Group.objects.create(name="Sample group")

        with self.assertLogs(LOGGER, "INFO") as logs:
            self.client.post(reverse("wagtailusers_groups:delete", args=[group.pk]))

        self.assertIn("action=wagtail.delete model=auth.group", logs.output[0])


class LoggingSettingsTestCase(SimpleTestCase):
    def is_kept(self, name, status_code):
        record = logging.LogRecord(name, logging.WARNING, __file__, 1, "message", None, None)
        record.status_code = status_code
        return settings.LOGGING["filters"]["skip_404"]["callback"](record)

    def test_only_404_are_ignored(self):
        self.assertFalse(self.is_kept("django.request", 404))
        self.assertTrue(self.is_kept("django.request", 403))
        self.assertTrue(self.is_kept("django.security.csrf", 403))
