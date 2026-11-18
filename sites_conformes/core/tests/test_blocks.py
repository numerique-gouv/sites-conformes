from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.translation import gettext
from wagtail.blocks.struct_block import StructBlockValidationError
from wagtail.images import get_image_model
from wagtail.images.tests.utils import get_test_image_file
from wagtail.models import Page
from wagtail.rich_text import RichText
from wagtail.test.utils import WagtailPageTestCase

from sites_conformes.blog.models import BlogEntryPage, BlogIndexPage, Category
from sites_conformes.core.blocks.basics import CenteredImageBlock, QuoteBlock
from sites_conformes.core.blocks.heros import HeroBackgroundImageBlock, HeroImageAndTextBlock, OldHero
from sites_conformes.core.blocks.layout import (
    FullWidthBackgroundBlock,
    FullWidthBackgroundWithSidemenuBlock,
    MultiColumnsWithTitleBlock,
)
from sites_conformes.core.constants import (
    EXAMPLE_IMAGE_BANNER_TITLE,
    EXAMPLE_IMAGE_ERROR_PATH,
    EXAMPLE_IMAGE_MAN_PATH,
)
from sites_conformes.core.models import ContentPage
from sites_conformes.core.utils import import_image
from sites_conformes.events.models import EventEntryPage, EventsIndexPage

# Tests for blocks that have a value_class

User = get_user_model()


class TypedTableBlockTestCase(WagtailPageTestCase):
    def setUp(self) -> None:
        home = Page.objects.get(slug="home")

        body = [
            {
                "type": "table",
                "value": {
                    "columns": [
                        {"type": "text", "heading": "Name"},
                        {"type": "text", "heading": "Comment"},
                    ],
                    "rows": [
                        {
                            "values": [
                                '<p data-block-key="ab12c">Line 1</p>',
                                '<p data-block-key="def34g">Example text with <b>formating</b>.</p>',
                            ]
                        },
                        {
                            "values": [
                                '<p data-block-key="hij56k">Line 2</p>',
                                '<p data-block-key="lmn78o">Example other text with <b>formating</b>.</p>',
                            ]
                        },
                    ],
                    "caption": "Example table",
                },
            }
        ]

        self.content_page = home.add_child(
            instance=ContentPage(title="Sample table page", slug="content-page", body=body)
        )
        self.content_page.save()

    def test_page_with_table_is_renderable(self):
        self.assertPageIsRenderable(self.content_page)

    def test_page_with_table_has_content(self):
        response = self.client.get(self.content_page.url)

        self.assertInHTML(
            """<tr>
                <th scope="col">Name</th>
                <th scope="col">Comment</th>
        </tr>""",
            response.content.decode(),
        )

    def test_thead_row_is_not_shown_if_col_headings_are_empty(self):
        body = [
            {
                "type": "table",
                "value": {
                    "columns": [
                        {"type": "text", "heading": ""},
                        {"type": "text", "heading": ""},
                    ],
                    "rows": [
                        {
                            "values": [
                                '<p data-block-key="ab12c">Line 1</p>',
                                '<p data-block-key="def34g">Example text with <b>formating</b>.</p>',
                            ]
                        },
                        {
                            "values": [
                                '<p data-block-key="hij56k">Line 2</p>',
                                '<p data-block-key="lmn78o">Example other text with <b>formating</b>.</p>',
                            ]
                        },
                    ],
                    "caption": "Example table",
                },
            }
        ]

        self.content_page.body = body
        self.content_page.save()

        response = self.client.get(self.content_page.url)

        self.assertNotContains(
            response,
            "thead",
        )


class HorizontalCardBlockTestCase(WagtailPageTestCase):
    # Logic *should* be the same for a vertical card, but inside of a multiple columns block.
    def setUp(self):
        home = Page.objects.get(slug="home")
        self.admin = User.objects.create_superuser("test", "test@test.test", "pass")
        self.admin.save()

        body = [
            (
                "card",
                {
                    "title": "Sample card",
                    "description": RichText('<p data-block-key="test">This is a sample card.</p>'),
                },
            )
        ]
        self.content_page = home.add_child(
            instance=ContentPage(title="Sample cards page", slug="content-page", owner=self.admin, body=body)
        )
        self.content_page.save()

    def test_basic_card_is_renderable(self):
        self.assertPageIsRenderable(self.content_page)

    def test_basic_card_has_structure_and_content(self):
        url = self.content_page.url
        response = self.client.get(url)

        self.assertContains(
            response,
            "fr-card fr-card--horizontal",
        )
        self.assertInHTML("""<h3 class="fr-card__title">Sample card</h3>""", response.content.decode())
        self.assertInHTML(
            """<p class="fr-card__desc" data-block-key="test">This is a sample card.</p>""", response.content.decode()
        )

    def test_card_with_no_link_does_not_have_enlarge_class(self):
        url = self.content_page.url
        response = self.client.get(url)

        # The page header and footer have the class on the bloc-marque,
        # The card with no link should not, so count should be 2
        self.assertContains(response, "fr-enlarge-link", count=2)

    def test_card_with_main_link(self):
        body = [
            (
                "card",
                {
                    "title": "Sample card",
                    "description": "This is a sample card.",
                    "link": {
                        "link_type": "external_url",
                        "external_url": "https://www.info.gouv.fr",
                        "page": None,
                        "document": None,
                        "anchor": "",
                    },
                },
            )
        ]
        self.content_page.body = body
        self.content_page.save()

        url = self.content_page.url
        response = self.client.get(url)

        # Count = 3 (page header and footer, card)
        self.assertContains(response, "fr-enlarge-link", count=3)

        self.assertInHTML(
            """<a href="https://www.info.gouv.fr" target="_blank" rel="noopener noreferrer">Sample card
            <span class="fr-sr-only">Ouvre une nouvelle fenêtre</span></a>""",
            response.content.decode(),
        )

    def test_card_with_cta_links(self):
        body = [
            (
                "card",
                {
                    "title": "Sample card",
                    "description": "This is a sample card.",
                    "link": {
                        "link_type": "external_url",
                        "external_url": "https://www.info.gouv.fr",
                        "page": None,
                        "document": None,
                        "anchor": "",
                    },
                    "call_to_action": [
                        {
                            "type": "links",
                            "value": [
                                {
                                    "type": "link",
                                    "value": {
                                        "page": None,
                                        "text": "Lien externe",
                                        "external_url": "https://numerique.gouv.fr",
                                    },
                                }
                            ],
                        }
                    ],
                },
            )
        ]
        self.content_page.body = body
        self.content_page.save()

        url = self.content_page.url
        response = self.client.get(url)

        # Count = 3 (page header and footer, but not the card as it has several links)
        self.assertContains(response, "fr-enlarge-link", count=2)

        self.assertInHTML(
            """<a href="https://www.info.gouv.fr" target="_blank" rel="noopener noreferrer">Sample card
            <span class="fr-sr-only">Ouvre une nouvelle fenêtre</span></a>""",
            response.content.decode(),
        )

        self.assertInHTML(
            """<ul class="fr-links-group">
                <li>
                    <a href="https://numerique.gouv.fr" target="_blank" rel="noopener external">Lien externe</a>
                </li>
            </ul>""",
            response.content.decode(),
        )

    def test_card_with_cta_buttons(self):
        body = [
            (
                "card",
                {
                    "title": "Sample card",
                    "description": "This is a sample card.",
                    "link": {
                        "link_type": "external_url",
                        "external_url": "https://www.info.gouv.fr",
                        "page": None,
                        "document": None,
                        "anchor": "",
                    },
                    "call_to_action": [
                        {
                            "type": "buttons",
                            "value": [
                                {
                                    "type": "button",
                                    "value": {
                                        "page": None,
                                        "text": "Label",
                                        "button_type": "fr-btn fr-btn--secondary",
                                        "external_url": "https://numerique.gouv.fr",
                                    },
                                },
                            ],
                        }
                    ],
                },
            )
        ]
        self.content_page.body = body
        self.content_page.save()

        url = self.content_page.url
        response = self.client.get(url)

        # Count = 3 (page header and footer, but not the card as it has several links)
        self.assertContains(response, "fr-enlarge-link", count=2)

        self.assertInHTML(
            """<a href="https://www.info.gouv.fr" target="_blank" rel="noopener noreferrer">Sample card
            <span class="fr-sr-only">Ouvre une nouvelle fenêtre</span></a>""",
            response.content.decode(),
        )

        self.assertInHTML(
            """<div class="fr-btns-group fr-btns-group--inline-lg">
                  <a class="fr-btn fr-btn--secondary"
                  href="https://numerique.gouv.fr"
                  target="_blank"
                  rel="noopener external">Label <span class="fr-sr-only">Ouvre une nouvelle fenêtre</span></a>
            </div>""",
            response.content.decode(),
        )

    def test_card_with_basic_top_tag(self):
        body = [
            (
                "card",
                {
                    "title": "Sample card",
                    "description": "This is a sample card.",
                    "link": {
                        "link_type": "external_url",
                        "external_url": "https://www.info.gouv.fr",
                        "page": None,
                        "document": None,
                        "anchor": "",
                    },
                    "top_detail_badges_tags": [
                        {
                            "type": "tags",
                            "value": [
                                {
                                    "type": "tag",
                                    "value": {
                                        "link": {"page": None, "external_url": ""},
                                        "color": "purple-glycine",
                                        "label": "Tag 1",
                                        "is_small": False,
                                        "icon_class": "fr-icon-community-fill",
                                    },
                                },
                            ],
                        }
                    ],
                },
            )
        ]
        self.content_page.body = body
        self.content_page.save()

        url = self.content_page.url
        response = self.client.get(url)

        # Count = 3 (page header and footer, card)
        self.assertContains(response, "fr-enlarge-link", count=3)

        self.assertInHTML(
            """<a href="https://www.info.gouv.fr" target="_blank" rel="noopener noreferrer">Sample card
            <span class="fr-sr-only">Ouvre une nouvelle fenêtre</span></a>""",
            response.content.decode(),
        )

        self.assertInHTML(
            """<ul class="fr-tags-group">
                <li>
                    <p class="fr-tag fr-tag--purple-glycine fr-icon-community-fill fr-tag--icon-left">Tag 1</p>
                </li>
            </ul>""",
            response.content.decode(),
        )

    def test_card_with_linked_top_tag(self):
        body = [
            (
                "card",
                {
                    "title": "Sample card",
                    "description": "This is a sample card.",
                    "link": {
                        "link_type": "external_url",
                        "external_url": "https://www.info.gouv.fr",
                        "page": None,
                        "document": None,
                        "anchor": "",
                    },
                    "top_detail_badges_tags": [
                        {
                            "type": "tags",
                            "value": [
                                {
                                    "type": "tag",
                                    "value": {
                                        "link": {"page": None, "external_url": "https://numerique.gouv.fr"},
                                        "color": "purple-glycine",
                                        "label": "Tag 1",
                                        "is_small": False,
                                        "icon_class": "fr-icon-community-fill",
                                    },
                                },
                            ],
                        }
                    ],
                },
            )
        ]
        self.content_page.body = body
        self.content_page.save()

        url = self.content_page.url
        response = self.client.get(url)

        # Count = 3 (page header and footer, but not the card as it has several links)
        self.assertContains(response, "fr-enlarge-link", count=2)

        self.assertInHTML(
            """<a href="https://www.info.gouv.fr" target="_blank" rel="noopener noreferrer">Sample card
            <span class="fr-sr-only">Ouvre une nouvelle fenêtre</span></a>""",
            response.content.decode(),
        )

        self.assertInHTML(
            """<ul class="fr-tags-group">
                <li>
                    <a href="https://numerique.gouv.fr"
                    class="fr-tag fr-tag--purple-glycine fr-icon-community-fill fr-tag--icon-left">Tag 1</a>
                </li>
            </ul>""",
            response.content.decode(),
        )


class TileBlockTestCase(WagtailPageTestCase):
    def setUp(self):
        home = Page.objects.get(slug="home")
        self.admin = User.objects.create_superuser("test", "test@test.test", "pass")
        self.admin.save()

        body = [
            (
                "tile",
                {
                    "title": "Sample tile",
                    "description": RichText('<p data-block-key="test">This is a sample tile.</p>'),
                },
            )
        ]
        self.content_page = home.add_child(
            instance=ContentPage(title="Sample tiles page", slug="content-page", owner=self.admin, body=body)
        )
        self.content_page.save()

    def test_basic_tile_is_renderable(self):
        self.assertPageIsRenderable(self.content_page)

    def test_basic_tile_has_no_header_div(self):
        url = self.content_page.url

        response = self.client.get(url)

        self.assertNotContains(response, "fr-tile__header")

    def test_tile_with_image_has_div(self):
        image_file = EXAMPLE_IMAGE_ERROR_PATH
        image = import_image(image_file, "Sample image")

        body = [
            (
                "tile",
                {
                    "title": "Sample tile",
                    "description": RichText('<p data-block-key="test">This is a sample tile.</p>'),
                    "image": image,
                },
            )
        ]

        self.content_page.body = body
        self.content_page.save()

        url = self.content_page.url

        response = self.client.get(url)

        self.assertContains(response, "fr-tile__header")

    @override_settings(SF_SCHEME_DEPENDENT_SVGS=True)
    def test_tile_manages_svg_image_if_setting_allows(self):
        image_file = EXAMPLE_IMAGE_ERROR_PATH
        image = import_image(image_file, "Sample image")

        body = [
            (
                "tile",
                {
                    "title": "Sample tile",
                    "description": RichText('<p data-block-key="test">This is a sample tile.</p>'),
                    "image": image,
                },
            )
        ]

        self.content_page.body = body
        self.content_page.save()

        url = self.content_page.url

        response = self.client.get(url)

        self.assertContains(response, "fr-tile__pictogram")


class RecentEntriesBlockTestMixin:
    """Shared helpers and tests for blog / events recent-entries blocks.

    Concrete test cases set:
    - app_name: "blog" or "events"
    - entry_type: "post" or "event"
    - self.index_page (and a categorized entry under it) in setUp
    """

    app_name = ""
    entry_type = ""

    def setUp(self):
        super().setUp()
        self.home_page = Page.objects.get(slug="home")
        self.category = Category.objects.create(name="Category", slug="category")

    def create_page_with_recent_entries_block(self, app_name, show_filters, slug_suffix="", **block_overrides):
        stream_block_name = f"{app_name}_recent_entries"
        content_page_slug_prefix = f"{app_name}-recent-block"
        slug = f"{content_page_slug_prefix}-{slug_suffix}" if slug_suffix else content_page_slug_prefix

        index_page_field = "blog" if app_name == "blog" else "index_page"
        block_value = {
            "title": "Actus",
            "heading_tag": "h2",
            "entries_count": 4,
            "category_filter": self.category,
            "show_filters": show_filters,
            index_page_field: self.index_page,
        }
        block_value.update(block_overrides)

        return self.home_page.add_child(
            instance=ContentPage(
                title="Sample page",
                slug=slug,
                body=[(stream_block_name, block_value)],
            ),
        )

    def get_recent_entries_block(self, response, app_name):
        rendered_block_css_class = f"cmsfr-block-{app_name}-recent-entries"
        block = BeautifulSoup(response.content, "html.parser").select_one(
            f".{rendered_block_css_class}",
        )
        self.assertIsNotNone(block)
        return block

    def get_see_all_button(self, block):
        button = block.select_one("a.fr-btn")
        self.assertIsNotNone(button)
        return button

    def assert_see_all_button_targets_index(self, button):
        self.assertTrue(
            button["href"].startswith(self.index_page.url),
            f"Expected link to target {self.index_page.url!r}, got {button['href']!r}",
        )

    def test_recent_entries_block_is_renderable(self):
        content_page = self.create_page_with_recent_entries_block(
            app_name=self.app_name,
            show_filters=True,
        )
        self.assertPageIsRenderable(content_page)

    def test_filters_visible_when_enabled(self):
        content_page = self.create_page_with_recent_entries_block(
            app_name=self.app_name,
            show_filters=True,
        )
        response = self.client.get(content_page.url)
        block = self.get_recent_entries_block(response, self.app_name)

        self.assertIn(gettext("Filter by category"), block.get_text())
        pressed_filter = block.select_one('a.fr-tag[aria-pressed="true"]')
        self.assertIsNotNone(pressed_filter)
        self.assertEqual(pressed_filter.get_text(strip=True), self.category.name)

    def test_filters_hidden_when_disabled(self):
        content_page = self.create_page_with_recent_entries_block(
            app_name=self.app_name,
            show_filters=False,
            slug_suffix="no-filters",
        )
        response = self.client.get(content_page.url)
        block = self.get_recent_entries_block(response, self.app_name)

        self.assertNotIn(gettext("Filter by category"), block.get_text())
        self.assertIsNone(block.select_one("a.fr-tag[aria-pressed]"))

    def test_see_all_link_defaults_to_unfiltered_index(self):
        content_page = self.create_page_with_recent_entries_block(
            app_name=self.app_name,
            show_filters=True,
        )
        response = self.client.get(content_page.url)
        button = self.get_see_all_button(
            self.get_recent_entries_block(response, self.app_name),
        )

        self.assert_see_all_button_targets_index(button)
        self.assertNotIn("?", button["href"])  # type: ignore

    def test_see_all_link_includes_block_filters_when_configured(self):
        content_page = self.create_page_with_recent_entries_block(
            app_name=self.app_name,
            show_filters=True,
            slug_suffix="filtered-link",
            is_see_all_link_filtered=True,
        )
        response = self.client.get(content_page.url)
        button = self.get_see_all_button(
            self.get_recent_entries_block(response, self.app_name),
        )

        self.assert_see_all_button_targets_index(button)
        self.assertIn(f"category={self.category.slug}", button["href"])  # type: ignore

    def test_see_all_link_omits_query_when_unfiltered(self):
        content_page = self.create_page_with_recent_entries_block(
            app_name=self.app_name,
            show_filters=False,
            slug_suffix="unfiltered",
            category_filter=None,
        )
        response = self.client.get(content_page.url)
        button = self.get_see_all_button(
            self.get_recent_entries_block(response, self.app_name),
        )

        self.assert_see_all_button_targets_index(button)
        self.assertNotIn("?", button["href"])  # type: ignore

    def test_see_all_button_uses_default_text(self):
        see_all_button_default_label = f"See all {self.entry_type}s"

        content_page = self.create_page_with_recent_entries_block(
            app_name=self.app_name,
            show_filters=True,
        )
        response = self.client.get(content_page.url)
        button = self.get_see_all_button(
            self.get_recent_entries_block(response, self.app_name),
        )

        self.assertEqual(button.get_text(strip=True), gettext(see_all_button_default_label))

    def test_see_all_button_uses_custom_text(self):
        see_all_button_custom_label = f"Browse all {self.entry_type}s"

        content_page = self.create_page_with_recent_entries_block(
            app_name=self.app_name,
            show_filters=False,
            slug_suffix="custom-button",
            see_all_button_text=see_all_button_custom_label,
        )
        response = self.client.get(content_page.url)
        button = self.get_see_all_button(
            self.get_recent_entries_block(response, self.app_name),
        )

        self.assertEqual(button.get_text(strip=True), see_all_button_custom_label)

    def assert_card_title_tag(self, expected_tag, slug_suffix, **block_overrides):
        content_page = self.create_page_with_recent_entries_block(
            app_name=self.app_name,
            show_filters=False,
            slug_suffix=slug_suffix,
            **block_overrides,
        )
        response = self.client.get(content_page.url)
        card_title = self.get_recent_entries_block(response, self.app_name).select_one(".fr-card__title")

        self.assertIsNotNone(card_title)
        self.assertEqual(card_title.name, expected_tag)

    def test_card_titles_are_one_level_below_block_title(self):
        self.assert_card_title_tag("h3", "title-h2", heading_tag="h2")
        self.assert_card_title_tag("h4", "title-h3", heading_tag="h3")

    def test_card_titles_use_block_heading_level_without_title(self):
        self.assert_card_title_tag("h2", "no-title-h2", title="", heading_tag="h2")
        self.assert_card_title_tag("h3", "no-title-h3", title="", heading_tag="h3")

    def test_card_titles_default_when_heading_level_is_empty(self):
        self.assert_card_title_tag("h3", "empty-level", heading_tag="")
        self.assert_card_title_tag("h2", "empty-level-no-title", title="", heading_tag="")


class BlogRecentEntriesBlockTestCase(RecentEntriesBlockTestMixin, WagtailPageTestCase):
    app_name = "blog"
    entry_type = "post"

    def setUp(self):
        super().setUp()

        self.index_page = self.home_page.add_child(
            instance=BlogIndexPage(title="Actualités", slug="actualites"),
        )
        # Needed so the index exposes categories for the filter UI
        self.index_page.add_child(
            instance=BlogEntryPage(
                title="Article",
                slug="article",
                blog_categories=[self.category],
            ),
        )


class EventsRecentEntriesBlockTestCase(RecentEntriesBlockTestMixin, WagtailPageTestCase):
    app_name = "events"
    entry_type = "event"

    def setUp(self):
        super().setUp()

        self.index_page = self.home_page.add_child(
            instance=EventsIndexPage(title="Agenda", slug="agenda"),
        )
        # Needed so the index exposes categories for the filter UI
        self.index_page.add_child(
            instance=EventEntryPage(
                title="Formation",
                slug="formation",
                event_categories=[self.category],
            ),
        )


class HeroBackgroundImageBlockTestCase(WagtailPageTestCase):
    """
    Reproduces the bug:
      1. Create a "page de contenu" with an "En-tête avec arrière-plan" (hero with background).
      2. Publish with an image background.
      3. Edit the page and switch "Image ou couleur en arrière-plan" to a color.
      4. Re-save / publish.
      5. The published page renders a 500.
    """

    def setUp(self):
        home = Page.objects.get(slug="home")
        self.admin = User.objects.create_superuser("hero-bg-test", "test@test.test", "pass")

        image_file = EXAMPLE_IMAGE_ERROR_PATH
        self.image = import_image(image_file, "Hero background image")
        # The hero block's inner image uses ImageBlockWithDefault with this title;
        # its presence is what triggers the bug when an empty image dict is loaded
        # back from the StreamField JSON.
        self.default_image = import_image(image_file, EXAMPLE_IMAGE_BANNER_TITLE)

        hero_with_image = [
            (
                "hero_text_background_image",
                {
                    "text_content": {
                        "hero_title": "Sample hero",
                        "hero_subtitle": RichText("<p>Sample subtitle</p>"),
                        "position": "",
                    },
                    "buttons": [],
                    "background_color_or_image": "image",
                    "image": {
                        "image": {"image": self.image, "alt_text": "Image de fond", "decorative": False},
                        "image_positioning": "",
                        "image_mask": "",
                    },
                    "background_color": None,
                },
            )
        ]

        self.content_page = home.add_child(
            instance=ContentPage(
                title="Hero background bug page",
                slug="hero-background-bug",
                owner=self.admin,
                hero=hero_with_image,
                body=[],
            )
        )
        self.content_page.save()

    def test_hero_with_image_background_is_renderable(self):
        """Baseline: the page renders correctly with an image background."""
        self.assertPageIsRenderable(self.content_page)

    def test_hero_switched_from_image_to_color_is_renderable(self):
        """
        Bug reproduction: switching the background from image to color after
        an initial publish must not break rendering.
        """
        hero_with_color = [
            (
                "hero_text_background_image",
                {
                    "text_content": {
                        "hero_title": "Sample hero",
                        "hero_subtitle": RichText("<p>Sample subtitle</p>"),
                        "position": "",
                    },
                    "buttons": [],
                    "background_color_or_image": "color",
                    "image": {},
                    "background_color": "blue-france",
                },
            )
        ]
        self.content_page.hero = hero_with_color
        self.content_page.save()

        self.assertPageIsRenderable(self.content_page)

        response = self.client.get(self.content_page.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "background-color: var(--background-alt-blue-france)")

    def test_hero_switched_to_color_admin_edit_does_not_500(self):
        """
        After switching the background to a color, re-opening the admin edit page
        must not crash. Regression test for:
          TypeError: Field 'id' expected a number but got
          {'image': <Image: …>, 'alt_text': '', 'decorative': True}.
        The crash happens inside ImageBlock.get_form_state because
        ImageBlockWithDefault.get_default() returns a raw dict that is then
        forwarded to the image chooser widget as if it were an Image instance.
        """
        self.content_page.hero = [
            (
                "hero_text_background_image",
                {
                    "text_content": {
                        "hero_title": "Sample hero",
                        "hero_subtitle": RichText("<p>Sample subtitle</p>"),
                        "position": "",
                    },
                    "buttons": [],
                    "background_color_or_image": "color",
                    "image": {},
                    "background_color": "blue-france",
                },
            )
        ]
        self.content_page.save()

        self.client.force_login(self.admin)
        edit_url = reverse("wagtailadmin_pages:edit", args=[self.content_page.id])
        response = self.client.get(edit_url)
        self.assertEqual(response.status_code, 200)


class CenteredImageBlockTestCase(TestCase):
    def setUp(self):
        self.block = CenteredImageBlock()
        self.image = import_image(EXAMPLE_IMAGE_ERROR_PATH, "Centered image")

    def get_value(self, **kwargs):
        return self.block.to_python(
            {"image": {"image": self.image.pk, "decorative": True, "alt_text": ""}, "caption": "", **kwargs}
        )

    def test_ratio_crops_the_image(self):
        value = self.get_value(width="", image_ratio="fr-ratio-1x1")
        self.assertEqual(value.extra_classes(), "fr-responsive-img fr-ratio-1x1")

    def test_original_proportions_keep_the_width_option(self):
        value = self.get_value(width="fr-content-media--sm", image_ratio="original")
        self.assertEqual(value.extra_classes(), "fr-responsive-img cmsfr-image-original")

    def test_actual_size_shows_the_image_at_its_natural_size(self):
        value = self.get_value(width="natural", image_ratio="original")
        self.assertEqual(value.extra_classes(), "cmsfr-image-natural")

    def test_images_are_not_resized(self):
        # Like before the <picture> tag (#597): only the format changes, so "Actual size" keeps its pixel size
        self.image = get_image_model().objects.create(title="Large", file=get_test_image_file(size=(2000, 1000)))

        img = BeautifulSoup(self.block.render(self.get_value(width="natural")), "html.parser").select_one(
            "picture img"
        )
        self.assertTrue(img["src"].endswith(".webp"))
        self.assertEqual((img["width"], img["height"]), ("2000", "1000"))

    def test_new_blocks_keep_original_proportions_by_default(self):
        self.assertEqual(self.block.get_default()["image_ratio"], "original")

    def test_actual_size_requires_original_proportions(self):
        value = self.get_value(width="natural", image_ratio="fr-ratio-16x9")
        with self.assertRaises(StructBlockValidationError) as context:
            self.block.clean(value)
        self.assertIn("image_ratio", context.exception.block_errors)

        self.block.clean(self.get_value(width="natural", image_ratio="original"))


class HeroImageAndTextBlockTestCase(WagtailPageTestCase):
    def setUp(self):
        self.block = HeroImageAndTextBlock()
        self.image = import_image(EXAMPLE_IMAGE_MAN_PATH, "Hero image")

    def get_value(self, **kwargs):
        return self.block.to_python(
            {
                "text_content": {"hero_title": "Sample hero", "position": ""},
                "buttons": [],
                "image": {"image": self.image.pk, "decorative": False, "alt_text": "Hero alt"},
                "layout": {},
                **kwargs,
            }
        )

    def render_image(self, value):
        picture = BeautifulSoup(self.block.render(value), "html.parser").find("picture")
        self.assertTrue(picture.img["src"].endswith(".webp"))
        return picture.img

    def test_existing_heroes_stay_square(self):
        # Heroes saved before the format and size options existed
        value = self.get_value()

        self.assertEqual(value.image_filter_spec(), "fill-1200x1200")
        img = self.render_image(value)
        self.assertEqual(img["class"], ["fr-responsive-img", "fr-responsive-img--1x1"])  # type: ignore
        self.assertEqual(img["alt"], "Hero alt")  # type: ignore
        self.assertEqual(img.find_parent("div")["class"], ["cmsfr-hero-media"])  # type: ignore

    def test_ratio_formats_crop_around_the_focal_point(self):
        expected_specs = {
            "fr-responsive-img--16x9": "fill-1200x675",
            "fr-responsive-img--32x9": "fill-1200x338",
            "fr-responsive-img--3x4": "fill-900x1200",
            "fr-responsive-img--2x3": "fill-800x1200",
        }
        for image_format, filter_spec in expected_specs.items():
            with self.subTest(image_format=image_format):
                value = self.get_value(image_format=image_format)
                self.assertEqual(value.image_filter_spec(), filter_spec)

    def test_original_proportions_are_not_cropped(self):
        value = self.get_value(image_format="", image_size="sm")

        self.assertEqual(value.image_filter_spec(), "max-1200x1200")
        img = self.render_image(value)
        self.assertEqual(img["class"], ["cmsfr-hero-img"])  # type: ignore
        self.assertEqual(img.find_parent("div")["class"], ["cmsfr-hero-media", "cmsfr-hero-media--sm"])  # type: ignore

    def test_svg_images_are_not_converted(self):
        self.image = import_image("sites_conformes/static/artwork/technical-error.svg", "Hero svg")

        img = BeautifulSoup(self.block.render(self.get_value()), "html.parser").select_one("picture img")
        self.assertTrue(img["src"].endswith(".svg"))


class HeroBackgroundImageFormatTestCase(TestCase):
    def setUp(self):
        self.block = HeroBackgroundImageBlock()
        self.image = import_image(EXAMPLE_IMAGE_ERROR_PATH, "Hero background")

    def render_hero(self, background_color_or_image):
        value = self.block.to_python(
            {
                "text_content": {"hero_title": "Sample hero", "position": ""},
                "buttons": [],
                "background_color_or_image": background_color_or_image,
                "image": {
                    "image": {"image": self.image.pk, "decorative": True, "alt_text": ""},
                    "background_format": "16x9",
                },
                "background_color": "blue-france",
            }
        )
        return BeautifulSoup(self.block.render(value), "html.parser").find("div", class_="cmsfr-hero")

    def test_image_banner_uses_the_chosen_ratio(self):
        hero = self.render_hero("image")
        self.assertIn("fr-ratio-16x9", hero["class"])  # type: ignore
        self.assertNotIn("min-height: 650px", hero["style"])  # type: ignore

    def test_color_banner_ignores_the_image_format(self):
        hero = self.render_hero("color")
        self.assertNotIn("fr-ratio-16x9", hero["class"])  # type: ignore
        self.assertIn("min-height: 650px", hero["style"])  # type: ignore


class ImageUrlFormatTestCase(TestCase):
    """Images used through their URL (CSS backgrounds, quote) are converted to WebP, SVGs are kept."""

    def render_all(self, image):
        image_value = {"image": image.pk, "decorative": True, "alt_text": ""}
        blocks_and_values = {
            "full width background": (FullWidthBackgroundBlock(), {"bg_image": image.pk}),
            "full width background with side menu": (FullWidthBackgroundWithSidemenuBlock(), {"bg_image": image.pk}),
            "multicolumns": (MultiColumnsWithTitleBlock(), {"bg_image": image.pk}),
            "background hero": (
                HeroBackgroundImageBlock(),
                {"background_color_or_image": "image", "image": {"image": image_value}},
            ),
            "old hero": (OldHero(), {"header_image": image_value}),
            "quote": (QuoteBlock(), {"quote": "Citation", "image": image.pk}),
        }
        return {name: block.render(block.to_python(value)) for name, (block, value) in blocks_and_values.items()}

    def test_raster_images_are_converted_to_webp(self):
        image = import_image("sites_conformes/static/illustration/illustration-sites-faciles-homme-nuages.png", "png")
        for name, html in self.render_all(image).items():
            with self.subTest(name):
                self.assertRegex(html, r"/images/[^\s\"')]+\.webp")

    def test_svg_images_are_kept(self):
        image = import_image("sites_conformes/static/artwork/technical-error.svg", "svg")
        for name, html in self.render_all(image).items():
            with self.subTest(name):
                self.assertRegex(html, r"/images/[^\s\"')]+\.svg")
