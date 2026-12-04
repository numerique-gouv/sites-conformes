from io import StringIO
from unittest.mock import Mock, patch

import requests
from django.core.files.storage import storages
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, override_settings

RENDITIONS_SETTINGS = {
    "STORAGES": {
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
        "renditions": {
            "BACKEND": "django.core.files.storage.InMemoryStorage",
            "OPTIONS": {"base_url": "https://medias.example.gouv.fr/"},
        },
    },
    "WAGTAILIMAGES_RENDITION_STORAGE": "renditions",
}


@override_settings(**RENDITIONS_SETTINGS)
class CheckPublicRenditionsTestCase(SimpleTestCase):
    def run_command(self, response=None, error=None):
        stdout = StringIO()
        get = Mock(return_value=response, side_effect=error)
        with patch("sites_conformes.core.management.commands.check_public_renditions.requests.get", get):
            try:
                call_command("check_public_renditions", stdout=stdout)
            finally:
                self.stdout = stdout.getvalue()
                self.get = get

    def assert_test_file_deleted(self):
        _directories, files = storages["renditions"].listdir("")
        self.assertEqual(files, [])

    def test_success(self):
        self.run_command(Mock(status_code=200))

        self.get.assert_called_once_with("https://medias.example.gouv.fr/public-renditions-check.txt", timeout=10)
        self.assertIn("Public renditions are readable without credentials.", self.stdout)
        self.assert_test_file_deleted()

    def test_path_style_rejected(self):
        with self.assertRaisesMessage(CommandError, "HTTP 400. The provider rejects this URL format"):
            self.run_command(Mock(status_code=400))

        self.assert_test_file_deleted()

    def test_file_not_public(self):
        with self.assertRaisesMessage(CommandError, "HTTP 403. The file is not publicly readable"):
            self.run_command(Mock(status_code=403))

        self.assert_test_file_deleted()

    def test_network_error(self):
        with self.assertRaisesMessage(CommandError, "The test file could not be fetched"):
            self.run_command(error=requests.ConnectionError("unreachable"))

        self.assert_test_file_deleted()

    @override_settings(WAGTAILIMAGES_RENDITION_STORAGE=None)
    def test_public_renditions_disabled(self):
        with self.assertRaisesMessage(CommandError, "Public renditions are disabled"):
            call_command("check_public_renditions")
