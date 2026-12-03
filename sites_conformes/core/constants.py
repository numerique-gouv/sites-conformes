from pathlib import Path

from django.utils.translation import gettext_lazy as _

# Paths of the files shipped with the package, resolved from the package itself so that
# they don't depend on the current directory, on `BASE_DIR` or on `collectstatic`
PACKAGE_DIR = Path(__file__).resolve().parent.parent
PACKAGE_STATIC_DIR = PACKAGE_DIR / "static"
PAGE_TEMPLATES_ROOT = PACKAGE_DIR / "core" / "page_templates"

# Image collections provided with Sites Conformes (DSFR pictograms, default illustrations of the blocks).
# Their images are shared by every site.
DSFR_PICTOGRAMS_COLLECTION = "Pictogrammes DSFR"
DEFAULT_ILLUSTRATIONS_COLLECTION = "Illustrations par défaut"
BUILTIN_IMAGE_COLLECTIONS = [DSFR_PICTOGRAMS_COLLECTION, DEFAULT_ILLUSTRATIONS_COLLECTION]
# Their files: the pictograms are provided by django-dsfr and found through the static files finders,
# the illustrations are read from the package
DSFR_PICTOGRAMS_DIR = "dsfr/dist/artwork/pictograms"
DEFAULT_ILLUSTRATIONS_DIR = PACKAGE_STATIC_DIR / "illustration"

HEADER_FIELDS = [
    "header_image",
    "header_with_title",
    "header_color_class",
    "header_large",
    "header_darken",
    "header_cta_text",
    "header_cta_buttons",
]

BUTTON_TYPE_CHOICES = (
    ("fr-btn", _("Primary")),
    ("fr-btn fr-btn--secondary", _("Secundary")),
    ("fr-btn fr-btn--tertiary", _("Tertiary")),
    ("fr-btn fr-btn--tertiary-no-outline", _("Tertiary without border")),
)

BUTTON_ICON_SIDE = (
    ("fr-btn--icon-left", _("Left")),
    ("fr-btn--icon-right", _("Right")),
)

BUTTONS_ALIGN_CHOICES = (
    ("", _("Left")),
    ("fr-btns-group--center", _("Center")),
    ("fr-btns-group--right", _("Right")),
    ("fr-btns-group--right fr-btns-group--inline-reverse", _("Right (reverse order on desktop)")),
)

GRID_3_4_6_CHOICES = [
    ("3", "3/12"),
    ("4", "4/12"),
    ("6", "6/12"),
]

GRID_6_8_12_CHOICES = [
    ("6", _("small")),
    ("8", _("medium")),
    ("12", _("large")),
]

GRID_HORIZONTAL_ALIGN_CHOICES = [
    ("left", _("Left")),
    ("center", _("Center")),
    ("right", _("Right")),
]

GRID_VERTICAL_ALIGN_CHOICES = [
    ("top", _("Top")),
    ("middle", _("Middle")),
    ("bottom", _("Bottom")),
]

HEADING_CHOICES = [
    ("h2", _("Heading 2")),
    ("h3", _("Heading 3")),
    ("h4", _("Heading 4")),
    ("h5", _("Heading 5")),
    ("h6", _("Heading 6")),
    ("p", _("Paragraph")),
]

HEADING_CHOICES_2_5 = [
    ("h2", _("Heading 2")),
    ("h3", _("Heading 3")),
    ("h4", _("Heading 4")),
    ("h5", _("Heading 5")),
]

HORIZONTAL_CARD_IMAGE_RATIOS = [
    ("fr-card--horizontal-tier", "1/3"),
    ("fr-card--horizontal-half", "50/50"),
]

LEVEL_CHOICES = [
    ("error", _("Error")),
    ("success", _("Success")),
    ("info", _("Information")),
    ("warning", _("Warning")),
]

EXTRA_LIMITED_RICHTEXTFIELD_FEATURES = [
    "bold",
    "italic",
    "link",
    "document-link",
]

LIMITED_RICHTEXTFIELD_FEATURES = [
    "bold",
    "italic",
    "link",
    "document-link",
    "superscript",
    "subscript",
    "strikethrough",
    "text-left",
    "text-center",
    "text-right",
]

LIMITED_RICHTEXTFIELD_FEATURES_WITHOUT_LINKS = [
    "bold",
    "italic",
    "superscript",
    "subscript",
    "strikethrough",
]

LIMITED_RICHTEXTFIELD_FEATURES_WITH_HEADINGS = [
    "bold",
    "italic",
    "link",
    "document-link",
    "strikethrough",
    "h2",
    "h3",
    "h4",
]

LINK_SIZE_CHOICES = [
    ("fr-link--sm", _("Small")),
    ("", _("Medium")),
    ("fr-link--lg", _("Large")),
]

LINK_ICON_CHOICES = [
    ("", _("No icon")),
    ("fr-icon-arrow-right-line fr-link--icon-right", _("Icon on the right side")),
    ("fr-icon-arrow-right-line fr-link--icon-left", _("Icon on the left side")),
]

MEDIA_WIDTH_CHOICES = [
    ("fr-content-media--sm", _("Small")),
    ("", _("Medium")),
    ("fr-content-media--lg", _("Large")),
]

# Width choices for the centered image block: the standard sizes plus a neutral
# "Actual size" option that displays the image at its exact pixel size (used with
# the "Original proportions" format).
CENTERED_IMAGE_WIDTH_CHOICES = MEDIA_WIDTH_CHOICES + [("natural", _("Actual size"))]

# Image display format. Values are DSFR CSS classes that constrain the image to a
# ratio while cropping it cleanly (object-fit: cover). An empty value keeps the
# image's original proportions (no cropping).
IMAGE_FORMAT_CHOICES = [
    ("", _("Original proportions")),
    ("fr-responsive-img--1x1", _("Square (1:1)")),
    ("fr-responsive-img--16x9", "16:9"),
    ("fr-responsive-img--3x2", "3:2"),
    ("fr-responsive-img--4x3", "4:3"),
    ("fr-responsive-img--3x4", _("Portrait (3:4)")),
    ("fr-responsive-img--2x3", "2:3"),
    ("fr-responsive-img--32x9", _("Panoramic (32:9)")),
]

# Width of the image within its column, in the "image and text" hero. The default
# fills the column, as the image did before this option existed.
HERO_IMAGE_SIZE_CHOICES = [
    ("sm", _("Small")),
    ("md", _("Medium")),
    ("", _("Large")),
]

TEXT_SIZE_CHOICES = [
    ("fr-text--sm", _("Small")),
    ("", _("Medium")),
    ("fr-text--lg", _("Large")),
]

ALIGN_HORIZONTAL_CHOICES = [
    ("left", _("Left")),
    ("right", _("Right")),
]

ALIGN_HORIZONTAL_CHOICES_EXTENDED = [
    ("left", _("Left")),
    ("", _("Center")),
    ("right", _("Right")),
]

ALIGN_VERTICAL_CHOICES = [
    ("top", _("Top")),
    ("bottom", _("Bottom")),
]


ALIGN_VERTICAL_CHOICES_EXTENDED = [
    ("top", _("Top")),
    ("middle", _("Middle")),
    ("bottom", _("Bottom")),
]

TEMPLATE_EXAMPLE_BUTTON_LIST = [
    {
        "link_type": "external_url",
        "text": "Nous contacter",
        "external_url": "https://sites.beta.gouv.fr/contactez-nous/",
        "button_type": "fr-btn",
        "icon_side": "--",
        "anchor": "",
    },
    {
        "link_type": "external_url",
        "text": "Voir la vidéo",
        "external_url": "https://tube.numerique.gouv.fr/",
        "button_type": "fr-btn fr-btn--secondary",
        "icon_side": "--",
        "anchor": "",
    },
]

TEMPLATE_EXAMPLE_TAG_BADGE_LIST = [
    (
        "tags",
        [
            (
                "tag",
                {
                    "label": "Site vitrine",
                    "is_small": False,
                    "color": "",
                    "icon_class": {},
                    "link": {
                        "link_type": "",
                        "page": None,
                        "external_url": "",
                        "document": None,
                        "anchor": "",
                        "query_string": "",
                    },
                },
            ),
            (
                "tag",
                {
                    "label": "Blog",
                    "is_small": False,
                    "color": "",
                    "icon_class": {},
                    "link": {
                        "link_type": "",
                        "page": None,
                        "external_url": "",
                        "document": None,
                        "anchor": "",
                        "query_string": "",
                    },
                },
            ),
        ],
    ),
]
IMAGE_GRID_SIZE = [("80", _("Small (80px)")), ("140", _("Medium (140px)")), ("200", _("Large (200px)"))]

# Image example for templates
EXAMPLE_IMAGE_BANNER_TITLE = "Banner Sites Faciles Dimitri Iakymuk Unsplash"
EXAMPLE_IMAGE_BANNER_PATH = PACKAGE_STATIC_DIR / "illustration/Banner-Sites-Faciles-Dimitri-Iakymuk-unsplash.jpg"

EXAMPLE_IMAGE_WOMAN_TITLE = "Illustration Sites Faciles Femme Ordinateur"
EXAMPLE_IMAGE_WOMAN_PATH = PACKAGE_STATIC_DIR / "illustration/illustration-sites-faciles-femme-ordinateur.png"

EXAMPLE_IMAGE_MAN_TITLE = "Illustration Sites Faciles Homme Nuages"
EXAMPLE_IMAGE_MAN_PATH = PACKAGE_STATIC_DIR / "illustration/illustration-sites-faciles-homme-nuages.png"

EXAMPLE_IMAGE_PLACEHOLDER_TITLE = "Placeholder Sites Faciles"
EXAMPLE_IMAGE_PLACEHOLDER_PATH = PACKAGE_STATIC_DIR / "illustration/Placeholder-Sites-Faciles.png"

EXAMPLE_IMAGE_ERROR_TITLE = "Technical Error"
EXAMPLE_IMAGE_ERROR_PATH = PACKAGE_STATIC_DIR / "artwork/technical-error.svg"
