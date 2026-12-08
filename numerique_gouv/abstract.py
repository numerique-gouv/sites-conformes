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
    def has_old_hero(self):
        """True if the hero is a legacy "configurable header" (old_hero) block."""
        hero = getattr(self, "hero", None)
        return bool(hero) and hero[0].block_type == "old_hero"

    @property
    def old_hero_image(self):
        """Image of the legacy "configurable header", displayed inline on entry pages."""
        if self.has_old_hero:
            return self.hero[0].value.get("header_image")
        return None

    @property
    def get_preview_image(self):
        return self.preview_image or self.cover


class NumeriqueBasePage(HeroHeaderMixin, SitesConformesBasePage):
    body = StreamField(
        STREAMFIELD_COMMON_BLOCKS + STREAMFIELD_NUMERIQUE_BLOCKS,
        blank=True,
        use_json_field=True,
    )
