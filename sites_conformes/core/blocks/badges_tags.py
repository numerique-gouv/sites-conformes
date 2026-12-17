from django.utils.translation import gettext_lazy as _, pgettext_lazy
from dsfr.constants import COLOR_CHOICES_ILLUSTRATION, COLOR_CHOICES_SYSTEM
from wagtail import blocks

from .buttons_links import (
    IconPickerBlock,
    LinkWithoutLabelBlock,
)
from .utils import RawPreviewMixin

badge_level_choices = (
    ("", [("new", _("New")), ("grey", _("Grey"))]),
    (_("System colors"), COLOR_CHOICES_SYSTEM),
    (_("Illustration colors"), COLOR_CHOICES_ILLUSTRATION),
)


class BadgeBlock(RawPreviewMixin, blocks.StructBlock):
    text = blocks.CharBlock(label=_("Badge label"), required=False)
    color = blocks.ChoiceBlock(label=_("Badge color"), choices=badge_level_choices, required=False)
    hide_icon = blocks.BooleanBlock(label=_("Hide badge icon"), required=False)

    class Meta:
        preview_value = {"text": "Nouveau", "color": "new"}
        template = "sites_conformes_core/blocks/badge.html"


class BadgesListBlock(blocks.StreamBlock):
    badge = BadgeBlock(label=_("Badge"))

    class Meta:
        preview_value = [
            {"type": "badge", "value": {"text": "Nouveau", "color": "new"}},
            {"type": "badge", "value": {"text": "Information", "color": "info"}},
        ]
        icon = "list-ul"
        template = "sites_conformes_core/blocks/badges_list.html"


class TagBlock(RawPreviewMixin, blocks.StructBlock):
    label = blocks.CharBlock(label=_("Title"))
    is_small = blocks.BooleanBlock(label=_("Small tag"), required=False)
    color = blocks.ChoiceBlock(
        label=_("Tag color"),
        choices=COLOR_CHOICES_ILLUSTRATION,
        required=False,
        help_text=_("Only for clickable tags"),
    )
    icon_class = IconPickerBlock(label=_("Icon"), required=False)
    link = LinkWithoutLabelBlock(required=False)

    class Meta:
        preview_value = {"label": "Étiquette"}
        template = "sites_conformes_core/blocks/tag.html"


class TagListBlock(blocks.StreamBlock):
    tag = TagBlock(label=pgettext_lazy("DSFR Tag", "Tag"))

    class Meta:
        preview_value = [{"type": "tag", "value": {"label": f"Étiquette {number}"}} for number in (1, 2)]
        icon = "list-ul"
        template = "sites_conformes_core/blocks/tags_list.html"
