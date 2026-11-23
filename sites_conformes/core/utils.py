"""
Generic helpers for images and sites, with no dependency on the project models.

Helpers that need the project models (get or create pages, menus, collections…)
live in `sites_conformes.core.services.accessors` to avoid circular imports.
"""

from io import BytesIO
from pathlib import Path

from django.core.files.images import ImageFile
from dsfr.constants import IMAGE_RATIOS
from wagtail.images import get_image_model
from wagtail.models import Site

from sites_conformes.core.constants import INSTALLED_IMAGE_COLLECTIONS

Image = get_image_model()


def get_installed_image(title: str):
    """
    Returns the image with the given title among the images imported at installation
    (DSFR pictograms, default illustrations), or None.

    Other images are ignored: on an instance with several sites, an image of a site
    could have the same title.
    """
    return Image.objects.filter(
        title=title, collection__depth=2, collection__name__in=INSTALLED_IMAGE_COLLECTIONS
    ).first()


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
