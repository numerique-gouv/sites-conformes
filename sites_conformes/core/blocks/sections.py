from django import forms
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _
from wagtail import blocks
from wagtail.admin.telepath import register
from wagtail.blocks import StructValue
from wagtail.blocks.struct_block import StructBlockAdapter
from wagtail.images import get_image_model

from sites_conformes.core.constants import (
    ALIGN_HORIZONTAL_CHOICES,
    ALIGN_HORIZONTAL_CHOICES_EXTENDED,
    EXAMPLE_IMAGE_PLACEHOLDER_TITLE,
    EXAMPLE_IMAGE_WOMAN_TITLE,
    EXTRA_LIMITED_RICHTEXTFIELD_FEATURES,
    GRID_6_8_12_CHOICES,
    GRID_HORIZONTAL_ALIGN_CHOICES,
    IMAGE_GRID_SIZE,
    LIMITED_RICHTEXTFIELD_FEATURES_WITH_HEADINGS,
    TEMPLATE_EXAMPLE_TAG_BADGE_LIST,
)

from .basics import AccordionsBlock
from .buttons_links import ButtonBlock, LinkBlock
from .cards import VerticalCardBlock
from .layout import LayoutBlock
from .medias import ImageBlockWithDefault
from .utils import RawPreviewMixin, help_text_with_details

Image = get_image_model()


class BaseSection(blocks.StructBlock):
    section_title = blocks.CharBlock(label=_("Section title"), default="Titre de la section")
    layout = LayoutBlock(label=_("Layout"), collapsed=True)


class ResizedStructValue(StructValue):
    def extra_classes(self):
        """
        Define the extra classes for the resized text
        """
        width = self.get("width")
        alignment = self.get("alignment") or ""

        base_classes = {
            "": "cmsfr-text-content--center",
            "right": "cmsfr-text-content--right",
        }

        offsets = {
            "": {"8": "fr-col-offset-md-2", "6": "fr-col-offset-md-3"},
            "right": {"8": "fr-col-offset-md-4", "6": "fr-col-offset-md-6"},
        }

        base_class = base_classes.get(alignment, "")
        offset_class = offsets.get(alignment, {}).get(width, "")

        return f"{base_class} {offset_class}"


class ResizedTextSection(RawPreviewMixin, blocks.StructBlock):
    text = blocks.RichTextBlock(
        features=LIMITED_RICHTEXTFIELD_FEATURES_WITH_HEADINGS,
        label=_("Rich text"),
        default="<h3>En savoir plus</h3> </br> Lorem ipsum dolor sit amet, consectetur adipiscing elit, "
        "sed do eiusmod tempor incididunt ut labore et dolore magna aliqua."
        "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat."
        "Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur."
        "Excepteur sint occaecat cupidatat non proident, "
        "sunt in culpa qui officia deserunt mollit anim id est laborum.",
    )
    width = blocks.ChoiceBlock(choices=GRID_6_8_12_CHOICES, label=_("Block width"), default="8")
    alignment = blocks.ChoiceBlock(
        choices=ALIGN_HORIZONTAL_CHOICES_EXTENDED, label=_("Block alignment"), default="", required=False
    )

    class Meta:
        preview_value = {}  # the defaults of the child blocks
        template = "sites_conformes_core/blocks/sections/layout_text_block.html"
        value_class = ResizedStructValue
        form_classname = "struct-block resized-text-section"


class ResizedSectionAdapter(StructBlockAdapter):
    """
    Adapter to add the styling to the admin form
    """

    @cached_property
    def media(self):
        return forms.Media(
            css={"all": ("css/admin-block/resized-block-admin.css",)},
        )


register(ResizedSectionAdapter(), ResizedTextSection)


class ImageTextCTASection(RawPreviewMixin, blocks.StructBlock):
    text = blocks.RichTextBlock(
        label=_("Text block"),
        features=LIMITED_RICHTEXTFIELD_FEATURES_WITH_HEADINGS,
        default="<h3>Titre de la section</h3> </br> Lorem ipsum dolor sit amet, consectetur adipiscing elit, ",
    )
    position = blocks.ChoiceBlock(
        choices=ALIGN_HORIZONTAL_CHOICES,
        label=_("Text content position"),
        default="left",
        help_text=_("This field allows you to define the placement of text relative to adjacent content."),
    )
    button = ButtonBlock(
        label=_("Button"),
        default={
            "link_type": "external_url",
            "text": "Appel à l'action",
            "external_url": "https://tube.numerique.gouv.fr/",
            "button_type": "fr-btn fr-btn--secondary",
            "icon_side": "--",
        },
    )
    image = ImageBlockWithDefault(
        label=_("Image"),
        default_image_title=EXAMPLE_IMAGE_WOMAN_TITLE,
        default_image_decorative=True,
        help_text=help_text_with_details(
            _("Recommended size: at least 600 × 600 px. The image is displayed as a square."),
            _(
                "The image is cropped into a square keeping its focal point (to be set in the media library) "
                "in the frame, or around its center if there is none.<br>"
                "<strong>On desktop</strong>, it is displayed next to the text, on the opposite side to the position "
                "chosen for the text, in a square of up to 600 px.<br>"
                "<strong>On mobile</strong>, it moves below the text and takes up the full width of the screen, "
                "still as a square."
            ),
        ),
    )
    layout = LayoutBlock(label=_("Layout"), collapsed=True)

    class Meta:
        preview_value = {}  # the defaults of the child blocks
        template = "sites_conformes_core/blocks/sections/image_text_cta.html"


class ImageAndTextItems(blocks.StructBlock):
    image = ImageBlockWithDefault(
        label=_("Image"),
        help_text=help_text_with_details(
            _("Recommended size: at least 200 × 200 px. The image is displayed as a small square."),
            _(
                "The image is displayed as a square, at the size chosen in the “Image size of items” field "
                "of the section: 80, 140 or 200 px, on desktop as on mobile.<br>"
                "It is cropped into a square keeping its focal point (to be set in the media library) "
                "in the frame, or around its center if there is none."
            ),
        ),
    )
    title = blocks.CharBlock(label=_("Title"), required=True)
    text = blocks.RichTextBlock(
        default="Add a short description to help your visitors better understand what you offer.",
        label=_("Text"),
        features=EXTRA_LIMITED_RICHTEXTFIELD_FEATURES,
    )


class ImageAndTextListBlock(blocks.ListBlock):
    def get_default(self):
        images_titles = [
            "Pictogrammes DSFR — System — Success",
            "Pictogrammes DSFR — Institutions — Money",
            "Pictogrammes DSFR — System — Warning",
        ]

        items = []
        for index, image_title in enumerate(images_titles, start=1):
            image = Image.objects.filter(title=image_title).first()
            items.append(
                {
                    "image": {
                        "image": image,
                        "decorative": True,
                        "alt_text": "",
                    },
                    "title": f"{index}er point" if index == 1 else f"{index}ème point",
                    "text": "Ajoutez une courte description afin d’aider vos visiteurs "
                    "à mieux comprendre ce que vous proposez.",
                }
            )

        return items


class ImageAndTextGridSection(RawPreviewMixin, BaseSection):
    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        size = value["images_size"]
        filter_spec = f"fill-{size}x{size}"

        rendered_items = []
        for item in value["items"]:
            rendition = item["image"].get_rendition(filter_spec) if item["image"] else None
            rendered_items.append(
                {
                    "title": item["title"],
                    "text": item["text"],
                    "rendition": rendition,
                }
            )
        context["rendered_items"] = rendered_items
        return context

    items_alignement = blocks.ChoiceBlock(GRID_HORIZONTAL_ALIGN_CHOICES, default="left", label=_("Items alignement"))
    # The choiceblock determines the number of columns in the grid based on the number of items desired per row.
    items_per_row = blocks.ChoiceBlock(
        choices=[("6", "2"), ("4", "3"), ("3", "4")], default="4", label=_("Items per row")
    )
    images_size = blocks.ChoiceBlock(
        IMAGE_GRID_SIZE,
        default="80",
        help_text=_(
            "Images are always displayed in a square (1:1) ratio. "
            "Three sizes are available: if the original image is smaller than the selected size, "
            "it will be displayed at its maximum available size."
        ),
        label=_("Image size of items"),
    )
    items = ImageAndTextListBlock(
        ImageAndTextItems(),
        collapsed=True,
        label=_("Items"),
    )

    def get_preview_value(self):
        # The default of the items is a raw value, that the editing form accepts but not the template
        value = super().get_preview_value()
        value["items"] = self.child_blocks["items"].normalize(value["items"])
        return value

    class Meta:
        preview_value = {}  # the defaults of the child blocks
        template = "sites_conformes_core/blocks/sections/image_text_grid.html"
        form_classname = "struct-block image-text-grid-block"


class ImageAndTextGridAdapter(StructBlockAdapter):
    """
    Adapter to add the styling to the admin form
    """

    @cached_property
    def media(self):
        return forms.Media(
            css={"all": ("css/admin-block/image-text-grid-block-admin.css",)},
        )


register(ImageAndTextGridAdapter(), ImageAndTextGridSection)


class CTASection(RawPreviewMixin, BaseSection):
    text = blocks.RichTextBlock(
        label=_("Text"),
        default="Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididun",
        features=EXTRA_LIMITED_RICHTEXTFIELD_FEATURES,
    )
    button = ButtonBlock(
        label=_("Button"),
        default={
            "link_type": "external_url",
            "text": "Appel à l'action",
            "external_url": "https://tube.numerique.gouv.fr/",
            "button_type": "fr-btn",
            "icon_side": "--",
        },
    )

    class Meta:
        preview_value = {}  # the defaults of the child blocks
        template = "sites_conformes_core/blocks/sections/text-cta.html"
        form_classname = "struct-block cta-section"


class CTAGridAdapter(StructBlockAdapter):
    """
    Adapter to add the styling to the admin form
    """

    @cached_property
    def media(self):
        return forms.Media(
            css={"all": ("css/admin-block/cta-section-grid-block-admin.css",)},
        )


register(CTAGridAdapter(), CTASection)


class SpotLightItem(blocks.StreamBlock):
    card = VerticalCardBlock()

    def get_default(self):
        image_placeholder = Image.objects.filter(title=EXAMPLE_IMAGE_PLACEHOLDER_TITLE).first()

        default_card_data = {
            "title": "Titre de l'article",
            "heading_tag": "h3",
            "description": (
                "Lorem ipsum dolor sit amet, consectetur adipiscing elit, "
                "sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. "
                "Ut enim ad minim veniam, quis nostrud exercitation ullamco "
            ),
            "image": {
                "image": image_placeholder,
                "decorative": True,
                "alt_text": "",
            },
            "image_ratio": "",
            "image_badge": [],
            "link": {
                "link_type": "--",
                "page": None,
                "external_url": "",
                "document": None,
                "anchor": "",
                "query_string": "",
            },
            "top_detail_text": "",
            "top_detail_icon": {},
            "top_detail_badges_tags": TEMPLATE_EXAMPLE_TAG_BADGE_LIST,
            "bottom_detail_text": "",
            "bottom_detail_icon": {},
            "call_to_action": [],
            "grey_background": False,
            "no_background": False,
            "no_border": False,
            "shadow": False,
        }
        return [
            ("card", default_card_data),
            ("card", default_card_data),
            ("card", default_card_data),
        ]


class SpotlightSection(RawPreviewMixin, BaseSection):
    items_per_row = blocks.ChoiceBlock(
        choices=[("6", "2"), ("4", "3"), ("3", "4")], default="4", label=_("Items per row")
    )
    link = LinkBlock(
        label=_("Section link"),
        help_text="This link appears at the bottom left of the section if completed",
        required=False,
        collapsed=True,
    )
    items = SpotLightItem(label=_("Items"))

    def get_preview_value(self):
        # The default of the items is a raw value, that the editing form accepts but not the template
        value = super().get_preview_value()
        value["items"] = self.child_blocks["items"].normalize(value["items"])
        return value

    class Meta:
        preview_value = {}  # the defaults of the child blocks
        template = "sites_conformes_core/blocks/sections/spotlight.html"
        form_classname = "struct-block spotlight-grid-block"


class SpotlightSectionGridAdapter(StructBlockAdapter):
    """
    Adapter to add the styling to the admin form
    """

    @cached_property
    def media(self):
        return forms.Media(
            css={"all": ("css/admin-block/spotlight-grid-block-admin.css",)},
        )


register(SpotlightSectionGridAdapter(), SpotlightSection)


def get_accordion_default():
    description = (
        "Lorem ipsum dolor sit amet, consectetur adipiscing elit, "
        "sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. "
        "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat."
    )
    return [
        ("title", "Accordéon"),
        ("accordion", {"title": "Titre de l'accordéon 1", "content": f"<p>{description}</p>"}),
        ("accordion", {"title": "Titre de l'accordéon 2", "content": f"<p>{description}</p>"}),
    ]


# This doesn't heritate from BaseSection to reuse AccordionsBlock component.
class AccordionSection(RawPreviewMixin, blocks.StructBlock):
    accordion = AccordionsBlock(default=get_accordion_default(), label=_("Accordion"))
    layout = LayoutBlock(
        label=_("Layout"),
        collapsed=True,
    )

    class Meta:
        preview_value = {}  # the defaults of the child blocks
        template = "sites_conformes_core/blocks/sections/accordion_section.html"
