import requests
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.core.management.base import BaseCommand, CommandError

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
        "upload a test file to the renditions storage, fetch its URL without credentials, then delete it."
    )

    def handle(self, *args, **options):
        images_rendition_storage = getattr(settings, "WAGTAILIMAGES_RENDITION_STORAGE", None)
        if not images_rendition_storage:
            raise CommandError("Public renditions are disabled: set S3_HOST and S3_PUBLIC_RENDITIONS=True.")

        storage = storages[images_rendition_storage]
        name = storage.save("public-renditions-check.txt", ContentFile(b"ok"))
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

        self.stdout.write(self.style.SUCCESS("Public renditions are readable without credentials."))
