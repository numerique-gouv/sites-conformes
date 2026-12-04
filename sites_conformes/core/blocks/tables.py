from django.utils.translation import gettext_lazy as _
from wagtail import blocks
from wagtail.contrib.typed_table_block.blocks import TypedTableBlock
from wagtail.images.blocks import ImageBlock

from sites_conformes.core.constants import (
    LIMITED_RICHTEXTFIELD_FEATURES,
)

from .utils import RawPreviewMixin


class PictogramBlock(ImageBlock):
    # A subclass of ImageBlock with the height fixed to 80px.
    class Meta:
        icon = "image"
        template = "sites_conformes_core/widgets/pictogram.html"


class AdvancedTypedTableBlock(RawPreviewMixin, TypedTableBlock):
    row_heading = blocks.CharBlock(required=False, label=_("Row heading"))
    text = blocks.RichTextBlock(features=LIMITED_RICHTEXTFIELD_FEATURES, required=False, label=_("Text"))
    pictogram = PictogramBlock(required=False, label=_("Pictogram"))

    class Meta:
        preview_value = {
            "caption": "Titre du tableau",
            "columns": [{"type": "text", "heading": f"Colonne {number}"} for number in (1, 2, 3)],
            "rows": [{"values": ["<p>Donnée</p>"] * 3} for _row in range(3)],
        }
        icon = "table"
        template = "sites_conformes_core/blocks/typed_table_block.html"
        help_text = _('The "row heading" column type only works on the first column of the table.')
