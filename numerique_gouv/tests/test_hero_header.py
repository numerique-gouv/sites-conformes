import importlib
import json

from django.apps import apps
from django.utils import timezone
from wagtail.images import get_image_model
from wagtail.images.tests.utils import get_test_image_file

from numerique_gouv.models import (
    HubPages,
    NumeriqueBlogEntryPage,
    NumeriqueBlogIndexPage,
    NumeriqueEventPage,
    NumeriqueEventsIndexPage,
)
from numerique_gouv.tests.base import NumeriqueTestCase

legacy_header_migration = importlib.import_module("numerique_gouv.migrations.0101_legacy_header_to_hero")
wide_hero_migration = importlib.import_module("numerique_gouv.migrations.0102_entry_pages_wide_hero")


def old_hero(image=None, **kwargs):
    value = dict(kwargs)
    if image:
        value["header_image"] = {"image": image.id, "alt_text": "", "decorative": True}
    return [{"type": "old_hero", "value": value}]


def wide_hero(image, title, **kwargs):
    """A "vertical header" as created by the 0102 migration."""
    return wide_hero_migration.wide_hero_from_old_hero(old_hero(image, **kwargs), title)


class HeroHeaderTestCase(NumeriqueTestCase):
    def setUp(self):
        super().setUp()
        Image = get_image_model()
        self.hero_image = Image.objects.create(title="Hero", file=get_test_image_file(filename="hero.png"))
        self.legacy_image = Image.objects.create(title="Legacy", file=get_test_image_file(filename="legacy.png"))
        self.blog_index = self.add_page(self.home, NumeriqueBlogIndexPage, title="Actualités", slug="actualites")

    def add_post(self, **kwargs):
        return self.add_page(self.blog_index, NumeriqueBlogEntryPage, title="Article", slug="article", **kwargs)

    def assertTitleInHero(self, response, in_hero):
        """The page has a single <h1>, inside the hero banner or below the breadcrumb."""
        html = response.content.decode()
        self.assertEqual(html.count("<h1"), 1)
        self.assertEqual(html.index("<h1") < html.index("fr-breadcrumb"), in_hero)

    def add_event(self, **kwargs):
        events_index = self.add_page(self.home, NumeriqueEventsIndexPage, title="Événements", slug="evenements")
        return self.add_page(
            events_index,
            NumeriqueEventPage,
            title="Événement",
            event_date_start=timezone.now(),
            event_date_end=timezone.now(),
            **kwargs,
        )

    def assertHeroInContentColumn(self, response, image):
        """
        The vertical header is below the breadcrumb, with its title as the only <h1>.
        Its text comes first in the HTML: the cmsfr-order__2 class displays it below the image.
        """
        html = response.content.decode()
        self.assertNotContains(response, "cmsfr-hero ")
        self.assertContains(response, "fr-content-media--sm")
        self.assertContains(response, "cmsfr-order__2")
        self.assertTitleInHero(response, in_hero=False)
        self.assertLess(html.index("fr-breadcrumb"), html.index(image.get_rendition("original").url))

    def test_blog_entry_displays_the_old_hero_banner(self):
        post = self.add_post(hero=old_hero(self.hero_image))

        response = self.client.get(post.url)

        self.assertEqual(post.cover.id, self.hero_image.id)
        self.assertContains(response, "cmsfr-hero")
        self.assertContains(response, self.hero_image.get_rendition("fill-1200x350").url)

    def test_blog_entry_ignores_the_legacy_header_image(self):
        post = self.add_post(hero=old_hero(self.hero_image), header_image=self.legacy_image)

        response = self.client.get(post.url)

        self.assertContains(response, self.hero_image.get_rendition("fill-1200x350").url)
        self.assertNotContains(response, "legacy")

    def test_blog_entry_title_follows_the_old_hero_checkbox(self):
        post = self.add_post(hero=old_hero(self.hero_image, header_with_title=False))
        self.assertTitleInHero(self.client.get(post.url), in_hero=False)

        post.hero = old_hero(self.hero_image, header_with_title=True)
        post.save()
        self.assertTitleInHero(self.client.get(post.url), in_hero=True)

    def test_blog_entry_without_hero_shows_the_title(self):
        post = self.add_post()

        response = self.client.get(post.url)

        self.assertNotContains(response, "cmsfr-hero")
        self.assertTitleInHero(response, in_hero=False)

    def test_blog_entry_renders_other_hero_types_at_the_top(self):
        post = self.add_post(
            hero=[
                {
                    "type": "hero_text_image",
                    "value": {
                        "text_content": {"title": "Titre du hero"},
                        "image": {"image": self.hero_image.id, "alt_text": "", "decorative": True},
                    },
                }
            ]
        )

        response = self.client.get(post.url)

        html = response.content.decode()
        self.assertContains(response, "cmsfr-hero-media")
        self.assertLess(html.index("cmsfr-hero-media"), html.index("fr-breadcrumb"))

    def test_blog_entry_displays_the_vertical_header_in_the_content_column(self):
        post = self.add_post(hero=wide_hero(self.hero_image, "Article"))

        self.assertHeroInContentColumn(self.client.get(post.url), self.hero_image)

    def test_event_entry_displays_the_old_hero_banner(self):
        event = self.add_event(hero=old_hero(self.hero_image, header_with_title=True))

        response = self.client.get(event.url)

        self.assertContains(response, self.hero_image.get_rendition("fill-1200x350").url)
        self.assertTitleInHero(response, in_hero=True)

    def test_event_entry_displays_the_vertical_header_in_the_content_column(self):
        event = self.add_event(hero=wide_hero(self.hero_image, "Événement"))

        self.assertHeroInContentColumn(self.client.get(event.url), self.hero_image)

    def test_preview_image_falls_back_on_the_hero_image(self):
        post = self.add_post(hero=old_hero(self.hero_image), header_image=self.legacy_image)

        self.assertEqual(post.get_preview_image.id, self.hero_image.id)

    def test_hub_page_heading_and_cards_use_the_hero(self):
        post = self.add_post(hero=old_hero(self.hero_image))
        post.page_tags.add(self.tag_ia)
        post.save()
        hub = self.add_page(
            self.home,
            HubPages,
            title="Hub",
            slug="hub",
            display_actualites=True,
            content_source="page_tag",
            page_tag=self.tag_ia,
            hero=old_hero(self.legacy_image, header_with_title=True, header_color_class="grey"),
        )

        response = self.client.get(hub.url)

        self.assertContains(response, self.legacy_image.get_rendition("fill-1200x350").url)
        self.assertContains(response, self.hero_image.file.url)
        self.assertTitleInHero(response, in_hero=True)


class LegacyHeaderMigrationTestCase(NumeriqueTestCase):
    def setUp(self):
        super().setUp()
        self.image = get_image_model().objects.create(title="Image", file=get_test_image_file())
        self.blog_index = self.add_page(self.home, NumeriqueBlogIndexPage, title="Actualités", slug="actualites")

    def migrate(self):
        legacy_header_migration.migrate_legacy_header_to_hero(apps, None)

    def test_legacy_header_is_copied_into_the_hero(self):
        post = self.add_page(
            self.blog_index,
            NumeriqueBlogEntryPage,
            title="Article",
            header_image=self.image,
            header_with_title=True,
            header_color_class="grey",
        )

        self.migrate()

        post.refresh_from_db()
        self.assertEqual(post.hero[0].block_type, "old_hero")
        self.assertEqual(post.cover.id, self.image.id)
        self.assertTrue(post.hero[0].value["header_with_title"])
        self.assertEqual(post.hero[0].value["header_color_class"], "grey")

    def test_unpublished_draft_is_migrated_too(self):
        post = self.add_page(self.blog_index, NumeriqueBlogEntryPage, title="Article", live=False)
        post.header_image = self.image
        post.save_revision()

        self.migrate()

        post.refresh_from_db()
        hero = json.loads(post.latest_revision.content["hero"])
        self.assertEqual(hero[0]["type"], "old_hero")
        self.assertEqual(hero[0]["value"]["header_image"]["image"], self.image.id)

    def test_existing_hero_is_left_unchanged(self):
        other_image = get_image_model().objects.create(title="Autre", file=get_test_image_file())
        post = self.add_page(
            self.blog_index,
            NumeriqueBlogEntryPage,
            title="Article",
            header_image=self.image,
            hero=old_hero(other_image),
        )

        self.migrate()

        post.refresh_from_db()
        self.assertEqual(post.cover.id, other_image.id)

    def test_page_without_legacy_header_is_left_unchanged(self):
        post = self.add_page(self.blog_index, NumeriqueBlogEntryPage, title="Article")

        self.migrate()

        post.refresh_from_db()
        self.assertEqual(len(post.hero), 0)


class WideHeroMigrationTestCase(NumeriqueTestCase):
    def setUp(self):
        super().setUp()
        self.image = get_image_model().objects.create(title="Image", file=get_test_image_file())
        self.blog_index = self.add_page(self.home, NumeriqueBlogIndexPage, title="Actualités", slug="actualites")

    def migrate(self):
        wide_hero_migration.migrate_entry_pages_to_wide_hero(apps, None)

    def assertWideHero(self, page, title, subtitle=""):
        page.refresh_from_db()
        self.assertEqual(len(page.hero), 1)
        block = page.hero[0]
        self.assertEqual(block.block_type, "hero_text_wide_image")
        self.assertEqual(block.value["text_content"]["hero_title"], title)
        self.assertEqual(block.value["text_content"]["hero_subtitle"].source, subtitle)
        self.assertEqual(block.value["text_content"]["position"], "bottom")
        self.assertEqual(block.value["image"]["image_width"], "fr-content-media--sm")
        self.assertEqual(block.value["image"]["image_ratio"], "")
        self.assertEqual(block.value["layout"]["top_margin"], 0)
        self.assertEqual(block.value["layout"]["bottom_margin"], 0)
        self.assertEqual(page.cover.id, self.image.id)

    def test_blog_entry_old_hero_becomes_a_vertical_header(self):
        post = self.add_page(self.blog_index, NumeriqueBlogEntryPage, title="Article", hero=old_hero(self.image))

        self.migrate()

        self.assertWideHero(post, "Article")

    def test_event_entry_old_hero_becomes_a_vertical_header(self):
        events_index = self.add_page(self.home, NumeriqueEventsIndexPage, title="Événements", slug="evenements")
        event = self.add_page(
            events_index,
            NumeriqueEventPage,
            title="Événement",
            event_date_start=timezone.now(),
            event_date_end=timezone.now(),
            hero=old_hero(self.image, header_cta_text="<p>Mardi 17 novembre</p>"),
        )

        self.migrate()

        self.assertWideHero(event, "Événement", subtitle="<p>Mardi 17 novembre</p>")

    def test_unpublished_draft_is_migrated_too(self):
        post = self.add_page(self.blog_index, NumeriqueBlogEntryPage, title="Article", hero=old_hero(self.image))
        post.title = "Nouveau titre"
        post.save_revision()

        self.migrate()

        post.refresh_from_db()
        hero = json.loads(post.latest_revision.content["hero"])
        self.assertEqual(hero[0]["type"], "hero_text_wide_image")
        self.assertEqual(hero[0]["value"]["text_content"]["hero_title"], "Nouveau titre")
        self.assertEqual(hero[0]["value"]["image"]["image"]["image"], self.image.id)

    def test_other_heroes_are_left_unchanged(self):
        without_hero = self.add_page(self.blog_index, NumeriqueBlogEntryPage, title="Sans hero", slug="sans-hero")
        without_image = self.add_page(
            self.blog_index,
            NumeriqueBlogEntryPage,
            title="Sans image",
            slug="sans-image",
            hero=old_hero(header_color_class="grey"),
        )
        hub = self.add_page(
            self.home,
            HubPages,
            title="Hub",
            slug="hub",
            content_source="page_tag",
            page_tag=self.tag_ia,
            hero=old_hero(self.image),
        )

        self.migrate()

        without_hero.refresh_from_db()
        without_image.refresh_from_db()
        hub.refresh_from_db()
        self.assertEqual(len(without_hero.hero), 0)
        self.assertEqual(without_image.hero[0].block_type, "old_hero")
        self.assertEqual(hub.hero[0].block_type, "old_hero")
