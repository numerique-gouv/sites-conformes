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
    def get_preview_image(self):
        return self.preview_image or self.cover


class NumeriqueBasePage(HeroHeaderMixin, SitesConformesBasePage):
    body = StreamField(
        STREAMFIELD_COMMON_BLOCKS + STREAMFIELD_NUMERIQUE_BLOCKS,
        blank=True,
        use_json_field=True,
    )
