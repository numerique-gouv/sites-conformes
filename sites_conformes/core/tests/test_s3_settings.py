import os
import runpy
from unittest.mock import patch

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from storages.backends.s3 import S3Storage

from sites_conformes.core.checks import check_public_renditions_domain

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
    "S3_PUBLIC_RENDITIONS_DOMAIN": "",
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


class S3PublicRenditionsDomainTestCase(SimpleTestCase):
    def test_renditions_served_from_custom_domain(self):
        loaded_settings = load_settings(
            S3_PUBLIC_RENDITIONS="True",
            S3_PUBLIC_RENDITIONS_DOMAIN="medias.example.gouv.fr",
            S3_ADDRESSING_STYLE="virtual",
        )

        self.assertEqual(
            storage_url(loaded_settings, "renditions"),
            "https://medias.example.gouv.fr/medias/images/photo.jpg",
        )

    def test_original_files_stay_on_the_provider_and_signed(self):
        loaded_settings = load_settings(
            S3_PUBLIC_RENDITIONS="True",
            S3_PUBLIC_RENDITIONS_DOMAIN="medias.example.gouv.fr",
        )

        url = storage_url(loaded_settings, "default")

        self.assertTrue(url.startswith("https://s3.eu-west-par.io.cloud.ovh.net/my-bucket/medias/images/photo.jpg?"))
        self.assertIn("X-Amz-Signature=", url)


def renditions_storages(custom_domain):
    return {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "renditions": {"BACKEND": "storages.backends.s3.S3Storage", "OPTIONS": {"custom_domain": custom_domain}},
    }


class S3PublicRenditionsDomainCheckTestCase(SimpleTestCase):
    def test_https_prefix_is_an_error(self):
        with override_settings(STORAGES=renditions_storages("https://medias.example.gouv.fr")):
            errors = check_public_renditions_domain(None)

        self.assertEqual([error.id for error in errors], ["sites_conformes_core.E002"])

    def test_http_prefix_is_an_error(self):
        with override_settings(STORAGES=renditions_storages("HTTP://medias.example.gouv.fr")):
            errors = check_public_renditions_domain(None)

        self.assertEqual([error.id for error in errors], ["sites_conformes_core.E002"])

    def test_bare_domain_is_valid(self):
        with override_settings(STORAGES=renditions_storages("medias.example.gouv.fr")):
            self.assertEqual(check_public_renditions_domain(None), [])

    def test_no_renditions_storage(self):
        with override_settings(STORAGES={"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"}}):
            self.assertEqual(check_public_renditions_domain(None), [])
