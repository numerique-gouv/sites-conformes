import base64
import uuid

import requests
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.core.management.base import BaseCommand, CommandError

# A 1x1 transparent PNG: the test file looks like a real rendition to any proxy, CDN or WAF filtering by type
TEST_IMAGE = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)

HINTS = {
    400: (
        "The provider rejects this URL format. On OVH (*.io.cloud.ovh.net), set S3_ADDRESSING_STYLE=virtual, "
        "or serve the renditions through your own domain with S3_PUBLIC_RENDITIONS_DOMAIN."
    ),
    403: (
        "The file is not publicly readable. Check that the bucket accepts per-object ACLs (public-read), "
        "or the configuration of the proxy behind S3_PUBLIC_RENDITIONS_DOMAIN."
    ),
    404: "The file is not found at this URL. Check that S3_PUBLIC_RENDITIONS_DOMAIN maps to the root of the bucket.",
}


class Command(BaseCommand):
    help = (
        "Check that image renditions are publicly readable (S3_PUBLIC_RENDITIONS): "
        "upload a test image next to the renditions, fetch its URL without credentials, check its content, "
        "then delete it."
    )

    def handle(self, *args, **options):
        images_rendition_storage = getattr(settings, "WAGTAILIMAGES_RENDITION_STORAGE", None)
        if not images_rendition_storage:
            raise CommandError("Public renditions are disabled: set S3_HOST and S3_PUBLIC_RENDITIONS=True.")

        # Stored in the "images" folder, like Wagtail renditions. The unique name keeps a cached copy of a previous
        # check from passing, and comparing the content catches a proxy that answers with another page.
        storage = storages[images_rendition_storage]
        name = storage.save(f"images/public-renditions-check-{uuid.uuid4().hex}.png", ContentFile(TEST_IMAGE))
        try:
            url = storage.url(name)
            self.stdout.write(f"Test file URL: {url}")
            try:
                response = requests.get(url, timeout=10)
            except requests.RequestException as e:
                raise CommandError(f"The test file could not be fetched: {e}") from e
        finally:
            storage.delete(name)

        if response.status_code != 200:
            hint = HINTS.get(response.status_code, "")
            raise CommandError(f"Anonymous request returned HTTP {response.status_code}. {hint}".strip())

        if response.content != TEST_IMAGE:
            raise CommandError(
                "Anonymous request returned HTTP 200, but not the test file. The URL serves something else: "
                "check the Host header sent to the bucket by the proxy behind S3_PUBLIC_RENDITIONS_DOMAIN."
            )

        self.stdout.write(self.style.SUCCESS("Public renditions are readable without credentials."))
