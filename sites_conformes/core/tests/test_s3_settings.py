import os
import runpy
from unittest.mock import patch

from django.conf import settings
from django.test import SimpleTestCase
from storages.backends.s3 import S3Storage

S3_ENV = {
    "S3_HOST": "s3.eu-west-par.io.cloud.ovh.net",
    "S3_BUCKET_NAME": "my-bucket",
    "S3_BUCKET_REGION": "eu-west-par",
    "S3_KEY_ID": "key-id",
    "S3_KEY_SECRET": "key-secret",
    "S3_LOCATION": "medias",
    "S3_PROTOCOL": "https",
    "S3_PUBLIC_HOST": "",
    "S3_ADDRESSING_STYLE": "",
    "S3_PUBLIC_RENDITIONS": "False",
}


def load_settings(**env):
    """Run config/settings.py in an isolated namespace, with the given environment variables."""
    with patch.dict(os.environ, {**S3_ENV, **env}):
        return runpy.run_path(str(settings.BASE_DIR / "config" / "settings.py"))


def storage_url(loaded_settings, alias, name="images/photo.jpg"):
    """Build the S3 storage declared under `alias` and return the URL of `name` (no network call)."""
    return S3Storage(**loaded_settings["STORAGES"][alias]["OPTIONS"]).url(name)


class S3AddressingStyleTestCase(SimpleTestCase):
    def test_path_style_by_default(self):
        loaded_settings = load_settings(S3_PUBLIC_RENDITIONS="True")

        self.assertNotIn("addressing_style", loaded_settings["STORAGES"]["default"]["OPTIONS"])
        self.assertEqual(
            storage_url(loaded_settings, "renditions"),
            "https://s3.eu-west-par.io.cloud.ovh.net/my-bucket/medias/images/photo.jpg",
        )

    def test_virtual_style_for_public_renditions(self):
        loaded_settings = load_settings(S3_PUBLIC_RENDITIONS="True", S3_ADDRESSING_STYLE="virtual")

        self.assertEqual(
            storage_url(loaded_settings, "renditions"),
            "https://my-bucket.s3.eu-west-par.io.cloud.ovh.net/medias/images/photo.jpg",
        )

    def test_virtual_style_keeps_original_files_signed(self):
        loaded_settings = load_settings(S3_PUBLIC_RENDITIONS="True", S3_ADDRESSING_STYLE="virtual")

        url = storage_url(loaded_settings, "default")

        self.assertTrue(url.startswith("https://my-bucket.s3.eu-west-par.io.cloud.ovh.net/medias/images/photo.jpg?"))
        self.assertIn("X-Amz-Signature=", url)
