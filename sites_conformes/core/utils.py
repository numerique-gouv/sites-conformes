"""
Generic helpers for images and sites, with no dependency on the project models.

Helpers that need the project models (get or create pages, menus, collections…)
live in `sites_conformes.core.services.accessors` to avoid circular imports.
"""

from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.files.images import ImageFile
from django.http import HttpRequest
from dsfr.constants import IMAGE_RATIOS
from wagtail.images import get_image_model
from wagtail.models import Site

Image = get_image_model()


def import_image(full_file_path: str | Path, title: str):
    """
    Import an image to the Wagtail medias based on its full path and return it.

    A new image is created at each call, even if the same file was already imported:
    use `overwrite_image` to update an existing one.
    """
    with open(full_file_path, "rb") as image_file:
        image = Image(
            file=ImageFile(BytesIO(image_file.read()), name=title),
            title=title,
        )
        image.save()
        return image


def overwrite_image(image, full_file_path: str | Path, title: str):
    """
    Overwrites the file for a Wagtail image instance,
    keeping the same database record and ID.
    """
    with open(full_file_path, "rb") as image_file:
        image.file = ImageFile(BytesIO(image_file.read()), name=title)
        image.save()

    return image


def get_closest_image_ratio(image) -> str:
    """
    Returns the DSFR ratio class (such as "fr-ratio-4x3") closest to the proportions of an image,
    or of any object with a width and a height, such as a rendition.

    The DSFR displays the images of content medias in 16:9 when no ratio is chosen,
    which distorts them: the closest ratio crops them as little as possible.
    """
    proportions = image.width / image.height

    def distance(choice):
        width, height = choice[1].split("x")
        return abs(int(width) / int(height) - proportions)

    return min(IMAGE_RATIOS, key=distance)[0]


def get_default_site() -> Site:
    """
    Returns the default site, or the first one if none is set.
    """
    site = Site.objects.filter(is_default_site=True).first()

    if not site:
        site = Site.objects.filter().first()

    return site  # type: ignore


def get_client_ip(request: HttpRequest) -> str | None:
    """
    Return the client IP address, taking the trusted reverse proxies into account.

    Used by django-axes (``AXES_CLIENT_IP_CALLABLE``) so that failed login attempts
    record the actual client rather than the proxy, whose address is in ``REMOTE_ADDR``.

    Each of the ``SF_TRUSTED_PROXY_COUNT`` proxies appends the address it received
    the request from to ``X-Forwarded-For``, so the client is the entry at that
    position from the right. Entries further left can be forged by the client and
    are ignored. With no trusted proxy, or a header too short to have been set by
    them, ``REMOTE_ADDR`` is used.
    """
    remote_addr = request.META.get("REMOTE_ADDR")
    count = settings.SF_TRUSTED_PROXY_COUNT
    if count <= 0:
        return remote_addr

    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ips = [ip.strip() for ip in forwarded_for.split(",") if ip.strip()]
    if len(ips) < count:
        return remote_addr
    return ips[-count]
