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


def old_hero(image=None, **kwargs):
    value = dict(kwargs)
    if image:
        value["header_image"] = {"image": image.id, "alt_text": "", "decorative": True}
    return [{"type": "old_hero", "value": value}]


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

    def assertImageInline(self, response, image):
        """The old_hero image is displayed inline above the title, not as a full-width banner."""
        html = response.content.decode()
        self.assertNotContains(response, "cmsfr-hero")
        self.assertContains(response, 'class="ng-image-max-100"')
        self.assertContains(response, image.get_rendition("width-450").url)
        self.assertLess(html.index(image.get_rendition("width-450").url), html.index("<h1"))

    def test_blog_entry_displays_the_old_hero_image_inline(self):
        post = self.add_post(hero=old_hero(self.hero_image))

        response = self.client.get(post.url)

        self.assertEqual(post.cover.id, self.hero_image.id)
        self.assertImageInline(response, self.hero_image)

    def test_blog_entry_ignores_the_legacy_header_image(self):
        post = self.add_post(hero=old_hero(self.hero_image), header_image=self.legacy_image)

        response = self.client.get(post.url)

        self.assertContains(response, self.hero_image.get_rendition("width-450").url)
        self.assertNotContains(response, "legacy")

    def test_blog_entry_with_old_hero_always_shows_the_title_below_the_breadcrumb(self):
        for with_title in (False, True):
            post = self.add_post(hero=old_hero(self.hero_image, header_with_title=with_title))
            self.assertTitleInHero(self.client.get(post.url), in_hero=False)
            post.delete()

    def test_blog_entry_without_hero_shows_the_title(self):
        post = self.add_post()

        response = self.client.get(post.url)

        self.assertNotContains(response, "cmsfr-hero")
        self.assertNotContains(response, "ng-image-max-100")
        self.assertTitleInHero(response, in_hero=False)

    def test_blog_entry_renders_other_hero_types_normally(self):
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

        self.assertContains(response, "cmsfr-hero-media")
        self.assertNotContains(response, "ng-image-max-100")

    def test_event_entry_displays_the_old_hero_image_inline(self):
        event = self.add_event(hero=old_hero(self.hero_image, header_with_title=True))

        response = self.client.get(event.url)

        self.assertImageInline(response, self.hero_image)
        self.assertTitleInHero(response, in_hero=False)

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
