from django import forms
from django.core.exceptions import ValidationError
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _
from dsfr.constants import COLOR_CHOICES_ILLUSTRATION, IMAGE_RATIOS
from wagtail import blocks
from wagtail.admin.telepath import register
from wagtail.blocks import StructValue
from wagtail.blocks.struct_block import StructBlockAdapter, StructBlockValidationError
from wagtail.images import get_image_model
from wagtail.images.blocks import ImageChooserBlock
from wagtail.snippets.blocks import SnippetChooserBlock

from sites_conformes.core.blocks.badges_tags import TagListBlock
from sites_conformes.core.blocks.buttons_links import (
    ButtonBlock,
    ButtonsHorizontalListBlock,
    IconPickerBlock,
    LinkWithoutLabelBlock,
    SingleLinkBlock,
)
from sites_conformes.core.blocks.medias import CustomImageBlock, example_image
from sites_conformes.core.blocks.utils import (
    PREVIEW_BUTTON,
    PREVIEW_TEXT,
    RawPreviewMixin,
    help_text_with_details,
)
from sites_conformes.core.constants import (
    ALIGN_HORIZONTAL_CHOICES,
    ALIGN_HORIZONTAL_CHOICES_EXTENDED,
    ALIGN_VERTICAL_CHOICES,
    CENTERED_IMAGE_WIDTH_CHOICES,
    EXAMPLE_IMAGE_BANNER_TITLE,
    EXAMPLE_IMAGE_WOMAN_TITLE,
    HEADING_CHOICES,
    LEVEL_CHOICES,
    LIMITED_RICHTEXTFIELD_FEATURES,
    TEXT_SIZE_CHOICES,
)

Image = get_image_model()

# Wagtail Block Documentation : https://docs.wagtail.org/en/stable/reference/streamfield/blocks.html


## Basic blocks
class TextContentBlock(blocks.StructBlock):
    hero_title = blocks.CharBlock(
        label=_("Title header"),
        required=False,
        help_text=_(
            "The title that will appear in the header of your page. If there is no header, the page title will appear."
        ),
        default=_("The title of your header"),
    )
    hero_subtitle = blocks.RichTextBlock(
        features=LIMITED_RICHTEXTFIELD_FEATURES,
        required=False,
        label=_("Text"),
        help_text=_("To give a brief description of what you do"),
        default=_("Add a short description of your organisation here to help visitors easily understand what you do."),
    )


class TextContentLeftRight(TextContentBlock):
    position = blocks.ChoiceBlock(
        choices=ALIGN_HORIZONTAL_CHOICES,
        label=_("Text content position"),
        default="left",
        help_text=_("This field allows you to define the placement of text relative to adjacent content."),
    )


class TextContentAllAlignments(TextContentBlock):
    position = blocks.ChoiceBlock(
        choices=ALIGN_HORIZONTAL_CHOICES_EXTENDED,
        label=_("Text content position"),
        default="",
        required=False,
        help_text=_("This field allows you to define the placement of text."),
    )


class TextContentVerticalAlignments(TextContentBlock):
    position = blocks.ChoiceBlock(
        choices=ALIGN_VERTICAL_CHOICES,
        label=_("Text content position"),
        default="bottom",
        help_text=_(
            "This field allows you to define the placement of text relative to adjacent content in vertical position."
        ),
    )


class AccordionBlock(blocks.StructBlock):
    title = blocks.CharBlock(label=_("Title"))
    content = blocks.RichTextBlock(label=_("Content"))


class AccordionsBlock(blocks.StreamBlock):
    title = blocks.CharBlock(label=_("Title"))
    accordion = AccordionBlock(label=_("Accordion"), min_num=1, max_num=15)

    class Meta:
        preview_value = [
            {"type": "title", "value": "Titre du groupe d’accordéons"},
            {"type": "accordion", "value": {"title": "Titre de l’accordéon 1", "content": PREVIEW_TEXT}},
            {"type": "accordion", "value": {"title": "Titre de l’accordéon 2", "content": PREVIEW_TEXT}},
        ]
        template = "sites_conformes_core/blocks/accordions.html"


class AlertBlock(RawPreviewMixin, blocks.StructBlock):
    title = blocks.CharBlock(label=_("Message title"), required=False)
    description = blocks.TextBlock(label=_("Message text"), required=False)
    level = blocks.ChoiceBlock(label=_("Message type"), choices=LEVEL_CHOICES)
    heading_tag = blocks.ChoiceBlock(
        label=_("Heading level"),
        choices=HEADING_CHOICES,
        default="h3",
        help_text=_("Adapt to the page layout. Defaults to heading 3."),
    )

    class Meta:
        preview_value = {
            "title": "Titre du message",
            "description": "Texte du message d’information.",
            "level": "info",
        }
        icon = "info-circle"
        template = "sites_conformes_core/blocks/alert.html"


class CalloutBlock(RawPreviewMixin, blocks.StructBlock):
    title = blocks.CharBlock(label=_("Title"), required=False)
    heading_tag = blocks.ChoiceBlock(
        label=_("Heading level"),
        choices=HEADING_CHOICES,
        default="h3",
        help_text=_("Adapt to the page layout. Defaults to heading 3."),
    )
    icon_class = IconPickerBlock(label=_("Icon"), required=False)

    text = blocks.RichTextBlock(label=_("Content"), features=LIMITED_RICHTEXTFIELD_FEATURES, required=False)
    button = ButtonBlock(label=_("Button"), required=False)
    color = blocks.ChoiceBlock(
        label=_("Color"),
        choices=COLOR_CHOICES_ILLUSTRATION,
        required=False,
    )

    class Meta:
        preview_value = {"title": "Titre de la mise en avant", "text": PREVIEW_TEXT}
        icon = "info-circle"
        template = "sites_conformes_core/blocks/callout.html"


class HighlightBlock(RawPreviewMixin, blocks.StructBlock):
    text = blocks.RichTextBlock(label=_("Content"), features=LIMITED_RICHTEXTFIELD_FEATURES)
    color = blocks.ChoiceBlock(
        label=_("Color"),
        choices=COLOR_CHOICES_ILLUSTRATION,
        required=False,
    )
    size = blocks.ChoiceBlock(
        label=_("Size"),
        choices=TEXT_SIZE_CHOICES,
        required=False,
    )

    class Meta:
        preview_value = {"text": PREVIEW_TEXT}
        icon = "info-circle"
        template = "sites_conformes_core/blocks/highlight.html"


class ImageAndTextBlock(RawPreviewMixin, blocks.StructBlock):
    image = CustomImageBlock(
        label=_("Image"),
        help_text=help_text_with_details(
            _("Recommended size: at least 600 px wide, whatever the width chosen."),
            _(
                "<strong>On desktop</strong>, the image is displayed next to the text. "
                "Its width depends on the “Image width” field below: "
                "about 250 px (3/12), 350 px (4/12), 450 px (5/12) or 560 px (6/12).<br>"
                "<strong>On mobile</strong>, the image moves above or below the text, depending on the "
                "“Image position” field, and takes up the full width of the screen (up to about 510 px).<br>"
                "The image is never cropped: it is scaled down to fit the available space, keeping its proportions."
            ),
        ),
    )
    image_side = blocks.ChoiceBlock(
        label=_("Image position"),
        choices=[
            ("left", _("Left (displayed above text in mobile view)")),
            ("left_below", _("Left (displayed below text in mobile view)")),
            ("right", _("Right (displayed below text in mobile view)")),
            ("right_above", _("Right (displayed above text in mobile view)")),
        ],
        default="right",
    )
    image_ratio = blocks.ChoiceBlock(
        label=_("Image width"),
        choices=[
            ("3", "3/12"),
            ("4", "4/12"),
            ("5", "5/12"),
            ("6", "6/12"),
        ],
        default="3",
        help_text=_(
            "Share of the block width taken up by the image on desktop, based on a 12-column grid: "
            "3/12 is a quarter, 6/12 is half. On mobile, the image always takes up the full width."
        ),
    )
    text = blocks.RichTextBlock(label=_("Rich text"))
    link = SingleLinkBlock(
        label=_("Link"),
        required=False,
        help_text=_("The link is shown at the bottom of the text block, with an arrow"),
    )

    def get_preview_value(self):
        value = super().get_preview_value()
        value["image"] = example_image(EXAMPLE_IMAGE_WOMAN_TITLE)
        return value

    class Meta:
        preview_value = {"text": f"<h3>Titre</h3>{PREVIEW_TEXT}"}
        icon = "image"
        template = "sites_conformes_core/blocks/image_and_text.html"


class CenteredImageStructValue(StructValue):
    def extra_classes(self):
        """
        Define the extra classes for the image
        """
        image_ratio = self.get("image_ratio")

        if image_ratio == "original":
            if self.get("width") == "natural":
                # Original proportions at the image's exact pixel size (width not
                # scaled), centered and capped to the column.
                return "cmsfr-image-natural"
            # Keep fr-responsive-img so the image fills the chosen width and is
            # resized by Small/Medium/Large (like the ratio modes); cmsfr-image-original
            # cancels the 16/9 aspect-ratio DSFR forces, so the image keeps its own
            # proportions (never cropped).
            return "fr-responsive-img cmsfr-image-original"
        if image_ratio:
            return f"fr-responsive-img {image_ratio}"
        return "fr-responsive-img"


class CenteredImageBlock(RawPreviewMixin, blocks.StructBlock):
    title = blocks.CharBlock(label=_("Title"), required=False)
    heading_tag = blocks.ChoiceBlock(
        label=_("Heading level"),
        choices=HEADING_CHOICES,
        required=False,
        default="h3",
        help_text=_("Adapt to the page layout. Defaults to heading 3."),
    )
    image = CustomImageBlock(
        label=_("Image"),
        help_text=help_text_with_details(
            _("Recommended size: at least 1200 px wide, 1920 px for the “Large” width."),
            _(
                "<strong>On desktop</strong>, the width of the image depends on the “Width” field below: "
                "900 px (small), 1200 px (medium) or the full width of the screen "
                "(large, 1920 px on a large screen).<br>"
                "Its height depends on the “Image ratio” field: the image is cropped to this format, "
                "around its center, unless “Original proportions” is chosen.<br>"
                "<strong>On mobile</strong>, the image takes up the full width of the screen, with the same ratio."
            ),
        ),
    )
    width = blocks.ChoiceBlock(
        label=_("Width"),
        choices=CENTERED_IMAGE_WIDTH_CHOICES,
        required=False,
        default="",
        help_text=_(
            "Allows you to adjust the width of the image on the page. "
            "In ‘large’ mode, the image occupies the entire available width. "
            "“Actual size” shows the image at its exact pixel size, without enlarging it: "
            "use it together with the “Original proportions” ratio."
        ),
    )
    image_ratio = blocks.ChoiceBlock(
        label=_("Image ratio"),
        choices=[("original", _("Original proportions"))] + list(IMAGE_RATIOS),
        required=False,
        default="original",
        help_text=_(
            "Image ratio is the ratio between width and height of the image. "
            "Choose “Original proportions” to keep the image's own ratio (never cropped), "
            "or a ratio to crop the image to that shape (square, horizontal or vertical)."
        ),
    )
    caption = blocks.CharBlock(label=_("Caption"), required=False)
    url = blocks.URLBlock(label=_("Link"), required=False)

    def clean(self, value):
        value = super().clean(value)
        if value.get("width") == "natural" and value.get("image_ratio") != "original":
            raise StructBlockValidationError(
                block_errors={
                    "image_ratio": ValidationError(
                        _("The “Actual size” width can only be used with the “Original proportions” ratio.")
                    )
                }
            )
        return value

    def get_preview_value(self):
        value = super().get_preview_value()
        value["image"] = example_image(EXAMPLE_IMAGE_BANNER_TITLE)
        return value

    class Meta:
        preview_value = {"caption": "Légende de l’image"}
        icon = "image"
        template = "sites_conformes_core/blocks/image.html"
        value_class = CenteredImageStructValue
        form_classname = "struct-block cmsfr-centered-image-block"


class CenteredImageBlockAdapter(StructBlockAdapter):
    """Lay out the width / image ratio fields side by side in the admin form."""

    @cached_property
    def media(self):
        return forms.Media(
            css={"all": ("css/admin-block/centered-image-block-admin.css",)},
        )


register(CenteredImageBlockAdapter(), CenteredImageBlock)


class QuoteBlock(RawPreviewMixin, blocks.StructBlock):
    image = ImageChooserBlock(
        label=_("Image"),
        required=False,
        help_text=_("Optional image of the author. The image will be adjusted to a square format (1:1) of 184px."),
    )
    quote = blocks.CharBlock(label=_("Quote"))
    author_name = blocks.CharBlock(label=_("Author name"), required=False)
    author_title = blocks.CharBlock(label=_("Author title"), required=False)
    color = blocks.ChoiceBlock(
        label=_("Color"),
        choices=COLOR_CHOICES_ILLUSTRATION,
        required=False,
    )

    class Meta:
        preview_value = {
            "quote": "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
            "author_name": "Prénom Nom",
            "author_title": "Fonction",
        }
        icon = "openquote"
        template = "sites_conformes_core/blocks/quote.html"


class SeparatorBlock(RawPreviewMixin, blocks.StructBlock):
    top_margin = blocks.IntegerBlock(label=_("Top margin"), min_value=0, max_value=15, default=3)
    bottom_margin = blocks.IntegerBlock(label=_("Bottom margin"), min_value=0, max_value=15, default=3)

    class Meta:
        preview_value = {}  # the defaults of the child blocks
        icon = "minus"
        template = "sites_conformes_core/blocks/separator.html"


class StepBlock(blocks.StructBlock):
    title = blocks.CharBlock(label=_("Title"))
    detail = blocks.TextBlock(label=_("Detail"), required=False)


class StepsListBlock(blocks.StreamBlock):
    step = StepBlock(label=_("Step"))


class StepperBlock(RawPreviewMixin, blocks.StructBlock):
    title = blocks.CharBlock(label=_("Title"))
    heading_tag = blocks.ChoiceBlock(
        label=_("Heading level"),
        choices=HEADING_CHOICES,
        default="h2",
        help_text=_("Adapt to the page layout. Defaults to heading 2."),
    )
    total = blocks.IntegerBlock(label=_("Number of steps"), min_value=1, max_value=8)
    current = blocks.IntegerBlock(label=_("Current step"), min_value=1, max_value=8)
    steps = StepsListBlock(label=_("Steps"))

    class Meta:
        preview_value = {
            "title": "Titre de l’étape en cours",
            "total": 3,
            "current": 1,
            "steps": [
                {"type": "step", "value": {"title": f"Étape {number}", "detail": "Détail de l’étape"}}
                for number in (1, 2, 3)
            ],
        }
        template = "sites_conformes_core/blocks/stepper.html"


class TextAndCTA(RawPreviewMixin, blocks.StructBlock):
    text = blocks.RichTextBlock(label=_("Rich text"), required=False)
    cta_buttons = blocks.StreamBlock(
        [
            (
                "buttons",
                ButtonsHorizontalListBlock(
                    help_text=_("""Please use only one primary button.
                        If you use icons, use them on all buttons and align them on the same side."""),
                    label=_("Buttons"),
                ),
            ),
        ],
        label=_("Call-to-action buttons"),
        max_num=1,
        required=False,
    )

    class Meta:
        preview_value = {
            "text": PREVIEW_TEXT,
            "cta_buttons": [{"type": "buttons", "value": [{"type": "button", "value": PREVIEW_BUTTON}]}],
        }
        icon = "link"
        template = "sites_conformes_core/blocks/text_and_cta.html"


class VerticalContactCardStructValue(blocks.StructValue):
    def display(self):
        contact = self.get("contact", None)

        name = self.get("name", "")
        if contact and not name:
            name = contact.name

        role = self.get("role", "")
        if contact and not role:
            role = contact.role

        organization = self.get("organization", "")
        if contact and not organization:
            organization = contact.organization.name

        image = self.get("image", "")
        if contact and not image:
            image = contact.image

        return {"name": name, "role": role, "organization": organization, "image": image}

    def enlarge_link(self):
        """
        Determine if we need (and can) enlarge the link on the card.
        This requires:
        - That a link is present
        - That no other link is used on the card (such as a tag with a link, or a call-to-action)
        """
        link = self.get("link")
        tags = self.get("tags")
        call_to_action = self.get("call_to_action", "")

        if not (link and link.url()):
            return False

        enlarge = True
        if len(call_to_action):
            enlarge = False
        elif len(tags):
            tags_list = tags.raw_data
            for tag in tags_list:
                if (
                    tag["value"]["link"]["page"] is not None
                    or tag["value"]["link"]["document"] is not None
                    or tag["value"]["link"]["external_url"] != ""
                ):
                    enlarge = False

        return enlarge


class VerticalContactCardBlock(RawPreviewMixin, blocks.StructBlock):
    contact = SnippetChooserBlock(
        "sites_conformes_blog.Person",
        label=_("Person"),
        help_text=_("Optional, all values can be manually specified or overriden below"),
        required=False,
    )
    link = LinkWithoutLabelBlock(
        label=_("Link"),
        required=False,
    )
    heading_tag = blocks.ChoiceBlock(
        label=_("Heading level"),
        choices=HEADING_CHOICES,
        required=False,
        default="h3",
        help_text=_("Adapt to the page layout. Defaults to heading 3."),
    )
    name = blocks.CharBlock(label=_("Name"), max_length=255, required=False)
    role = blocks.CharBlock(label=_("Role"), max_length=255, required=False)
    organization = blocks.CharBlock(label=_("Organization"), max_length=255, required=False)
    contact_info = blocks.CharBlock(label=_("Contact info"), max_length=500, required=False)
    image = ImageChooserBlock(label="Image", required=False)
    tags = TagListBlock(label=_("Tags"), required=False)

    class Meta:
        preview_value = {"name": "Prénom Nom", "role": "Fonction", "organization": "Organisation"}
        icon = "user"
        value_class = VerticalContactCardStructValue
        template = ("sites_conformes_core/blocks/contact_card_vertical.html",)
