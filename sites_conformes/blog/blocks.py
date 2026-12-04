from django.utils.translation import gettext_lazy as _
from wagtail import blocks
from wagtail.images.blocks import ImageChooserBlock

from sites_conformes.core.blocks.basics import ImageAndTextBlock, QuoteBlock
from sites_conformes.core.blocks.layout import MultiColumnsWithTitleBlock
from sites_conformes.core.blocks.utils import PREVIEW_TEXT, RawPreviewMixin, with_preview


class ContactCardBlock(RawPreviewMixin, blocks.StructBlock):
    name = blocks.CharBlock(label=_("Name"), max_length=255)
    role = blocks.CharBlock(label=_("Role"), max_length=255)
    organization = blocks.CharBlock(label=_("Organization"), max_length=255)
    contact_info = blocks.CharBlock(label=_("Contact info"), max_length=500, required=False)
    image = ImageChooserBlock(label="Image")

    class Meta:
        preview_value = {
            "name": "Prénom Nom",
            "role": "Fonction",
            "organization": "Organisation",
        }  # the defaults of the child blocks
        icon = "user"
        template = ("sites_conformes_blog/blocks/contact_card.html",)


COLOPHON_BLOCKS = [
    ("paragraph", with_preview(blocks.RichTextBlock(label=_("Rich text")), PREVIEW_TEXT)),
    (
        "imageandtext",
        ImageAndTextBlock(label="Bloc image et texte"),
    ),
    ("quote", QuoteBlock(label="Citation")),
    ("multicolumns", MultiColumnsWithTitleBlock(label="Multi-colonnes")),
    ("contact_card", ContactCardBlock(label=_("Contact card"))),
]
