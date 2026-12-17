"""
Helpers for the StreamField blocks: sample values for tests, and help texts for the admin.
"""

from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _
from wagtail import blocks
from wagtail.images.blocks import ImageBlock, ImageChooserBlock
from wagtail.rich_text import RichText
from wagtail.snippets.blocks import SnippetChooserBlock

try:
    from wagtailmarkdown.blocks import MarkdownBlock
except ImportError:
    MarkdownBlock = None


def block_to_sample_dict(block):
    """
    Returns a minimal valid Python value for the given Wagtail block instance.

    StructBlocks are filled recursively, StreamBlocks get a single entry (the first
    required child block) and ListBlocks are left empty. Chooser blocks (images,
    pages, documents, snippets) and StaticBlocks return None, so that the caller
    can substitute a real object when needed.

    Used in the tests to check that every block accepts a value, without having to
    write a sample value for each of them.
    """

    # Chooser blocks
    if isinstance(block, ImageChooserBlock):
        return None

    if isinstance(block, (blocks.PageChooserBlock, SnippetChooserBlock)):
        return None

    try:
        from wagtail.documents.blocks import DocumentChooserBlock

        if isinstance(block, DocumentChooserBlock):
            return None
    except ImportError:
        pass

    # ImageBlock is a StructBlock with image / alt_text / decorative fields
    if isinstance(block, ImageBlock):
        return {"image": None, "alt_text": "", "decorative": True}

    if isinstance(block, blocks.StaticBlock):
        return None

    # Text blocks
    if isinstance(block, blocks.RichTextBlock):
        return RichText("<p>Sample</p>")

    if isinstance(block, (blocks.CharBlock, blocks.TextBlock)):
        return "Sample text"

    if isinstance(block, blocks.URLBlock):
        return "https://example.com"

    if isinstance(block, blocks.EmailBlock):
        return "sample@example.com"

    if isinstance(block, blocks.RawHTMLBlock):
        return ""

    if MarkdownBlock is not None and isinstance(block, MarkdownBlock):
        return "## Sample\n\nText"

    # Numeric and boolean blocks
    if isinstance(block, blocks.IntegerBlock):
        min_val = getattr(block, "min_value", None)
        return min_val if min_val is not None else 0

    if isinstance(block, blocks.FloatBlock):
        return 0.0

    if isinstance(block, blocks.DecimalBlock):
        return 0

    if isinstance(block, blocks.BooleanBlock):
        return False

    # ChoiceBlock: return the first valid choice value
    # choices can be a flat list of (value, label) or a grouped list of (group, [(value, label), ...])
    if isinstance(block, blocks.ChoiceBlock):
        choices = block.field.choices
        for choice in choices:
            if isinstance(choice[1], (list, tuple)):
                for sub_value, _sub_label in choice[1]:
                    return sub_value
            else:
                return choice[0]
        return ""

    # StructBlock: recurse into child blocks
    if isinstance(block, blocks.StructBlock):
        result = {}
        for name, child_block in block.child_blocks.items():
            result[name] = block_to_sample_dict(child_block)
        return result

    # StreamBlock: one entry is enough to satisfy required/min_num constraints
    if isinstance(block, blocks.StreamBlock):
        entries = []
        for name, child_block in block.child_blocks.items():
            required = getattr(child_block, "required", True)
            min_num = getattr(child_block, "min_num", None)
            if required or (min_num is not None and min_num > 0):
                entries.append((name, block_to_sample_dict(child_block)))
                break
        return entries

    if isinstance(block, blocks.ListBlock):
        return []

    # Date blocks
    if isinstance(block, blocks.DateBlock):
        from datetime import date

        return date(2024, 1, 1)

    if isinstance(block, blocks.DateTimeBlock):
        from datetime import datetime

        return datetime(2024, 1, 1, 0, 0)

    if isinstance(block, blocks.TimeBlock):
        from datetime import time

        return time(0, 0)

    return ""


def stream_entry(block_name: str, block_instance) -> tuple:
    """
    Returns a `(block_name, sample_value)` tuple, ready to be added to the value of a StreamField.

    Convenience wrapper around `block_to_sample_dict`.
    """
    return (block_name, block_to_sample_dict(block_instance))


# Same markup as {% icon name="help" %}: the icon sprite is loaded on every Wagtail admin page
HELP_ICON = '<svg class="icon icon-help sf-help-details__icon" aria-hidden="true"><use href="#icon-help"></use></svg>'


def help_text_with_details(summary, details, details_label=None):
    """
    Returns a help text made of a short summary, always visible,
    and a collapsible section (<details>) holding the full explanation.

    `details_label` is the text of the button that opens the section. It defaults to
    "How is the image displayed?", as the helper is mostly used on image fields:
    pass another label for other kinds of fields.

    The result is lazy, so it can be used directly as the `help_text` of a block.
    The arguments are inserted without escaping: `details` can hold HTML markup.
    """
    if details_label is None:
        details_label = _("How is the image displayed?")
    return format_lazy(
        '{}<details class="sf-help-details"><summary>{}{}</summary>{}</details>',
        summary,
        HELP_ICON,
        details_label,
        details,
    )


# Sample contents for the block previews shown in the block picker of the admin
PREVIEW_TEXT = (
    "<p>Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt "
    "ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco.</p>"
)
PREVIEW_MARKDOWN = "## Titre\n\nTexte avec de l’**emphase** et [un lien](https://www.systeme-de-design.gouv.fr/)."
PREVIEW_HTML = "<p>Contenu en <strong>HTML</strong></p>"
PREVIEW_LINK = {"link_type": "external_url", "external_url": "https://www.systeme-de-design.gouv.fr/"}
PREVIEW_BUTTON = {**PREVIEW_LINK, "text": "Libellé du bouton", "button_type": "fr-btn"}
PREVIEW_CARD = {
    "title": "Titre de la carte",
    "description": PREVIEW_TEXT,
    "link": PREVIEW_LINK,
    "top_detail_text": "Détail",
}


def with_preview(block, value):
    """
    Sets the preview value of a block built in place, e.g. a RichTextBlock.

    Passed to the block constructor, the value would end up in the migrations of every StreamField using the block.
    """
    block.meta.preview_value = value
    return block


class RawPreviewMixin:
    """
    Reads `Meta.preview_value` as the JSON form stored in the database, not as a native value.

    Wagtail normalizes a native preview value without filling the child blocks left out,
    whereas `to_python` gives them their default: a preview value only lists what differs from the defaults.
    """

    def get_preview_value(self):
        return self.to_python(self.meta.preview_value)
