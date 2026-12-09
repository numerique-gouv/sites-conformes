from sites_conformes.core.abstract import SitesConformesBasePage
from sites_conformes.core.blocks import STREAMFIELD_COMMON_BLOCKS
from wagtail.fields import StreamField

from numerique_gouv.blocks import STREAMFIELD_NUMERIQUE_BLOCKS


class HeroHeaderMixin:
    """
    Use the `hero` StreamField instead of the legacy `header_*` model fields,
    which are no longer editable in the admin since sites_conformes moved them into the hero.
    """

    @property
    def hero_in_content_column(self):
        """
        True if the hero is a "vertical header" (hero_text_wide_image): entry pages display it
        below the breadcrumb, in the content column, like their former header image.
        """
        hero = getattr(self, "hero", None)
        return bool(hero) and hero[0].block_type == "hero_text_wide_image"

    @property
    def get_preview_image(self):
        return self.preview_image or self.cover


class NumeriqueBasePage(HeroHeaderMixin, SitesConformesBasePage):
    body = StreamField(
        STREAMFIELD_COMMON_BLOCKS + STREAMFIELD_NUMERIQUE_BLOCKS,
        blank=True,
        use_json_field=True,
    )
