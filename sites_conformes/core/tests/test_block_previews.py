from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from wagtail import blocks
from wagtail.models import Page

from sites_conformes.blog.blocks import COLOPHON_BLOCKS
from sites_conformes.blog.models import BlogIndexPage
from sites_conformes.core.blocks import HERO_STREAMFIELD_BLOCKS, STREAMFIELD_COMMON_BLOCKS
from sites_conformes.core.constants import EXAMPLE_IMAGE_BANNER_PATH, EXAMPLE_IMAGE_BANNER_TITLE
from sites_conformes.core.utils import import_image

# Blocks with nothing to show out of a page: invisible, embedding a third-party site, or listing pages of the site
NOT_PREVIEWABLE = {"anchor", "iframe", "video", "subpageslist", "blog_recent_entries", "events_recent_entries"}


def walk(block, picked, seen=None):
    """Collect in `picked` the blocks offered in a block picker, at any depth: the children of the StreamBlocks."""
    seen = set() if seen is None else seen
    if id(block) in seen:
        return
    seen.add(id(block))
    children = list(getattr(block, "child_blocks", {}).values())
    if isinstance(block, blocks.StreamBlock):
        picked.update({id(child): child for child in children})
    if isinstance(block, blocks.ListBlock):
        children.append(block.child_block)
    for child in children:
        walk(child, picked, seen)


class BlockPreviewTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser("admin", "admin@example.com", "pwd")
        cls.top_level = dict(STREAMFIELD_COMMON_BLOCKS + HERO_STREAMFIELD_BLOCKS + COLOPHON_BLOCKS)
        picked = {id(block): block for block in cls.top_level.values()}
        for block in cls.top_level.values():
            walk(block, picked)
        cls.all_blocks = list(picked.values())

    def setUp(self):
        self.client.force_login(self.user)

    def preview(self, block):
        return self.client.get(reverse("wagtailadmin_block_preview"), {"id": block.definition_prefix})

    def test_blocks_of_the_page_body_are_previewable(self):
        for name, block in self.top_level.items():
            with self.subTest(block=name):
                self.assertEqual(block.is_previewable, name not in NOT_PREVIEWABLE)

    def test_every_preview_renders_without_the_example_images(self):
        for block in self.all_blocks:
            if block.is_previewable:
                with self.subTest(block=f"{block.name} ({type(block).__name__})"):
                    self.assertEqual(self.preview(block).status_code, 200)

    def test_every_preview_renders_with_the_example_images(self):
        import_image(EXAMPLE_IMAGE_BANNER_PATH, EXAMPLE_IMAGE_BANNER_TITLE)
        for block in self.all_blocks:
            if block.is_previewable:
                with self.subTest(block=f"{block.name} ({type(block).__name__})"):
                    self.assertEqual(self.preview(block).status_code, 200)

    def test_recent_entries_are_previewed_once_the_site_has_an_index_page(self):
        block = self.top_level["blog_recent_entries"]
        Page.objects.get(slug="home").add_child(instance=BlogIndexPage(title="Actualités", slug="actualites"))

        response = self.preview(block)

        self.assertTrue(block.is_previewable)
        self.assertContains(response, "/actualites/")

    def test_preview_uses_the_site_styles_and_page_wrappers(self):
        response = self.preview(self.top_level["alert"])

        self.assertContains(response, "dsfr.min.css")
        self.assertContains(response, "cmsfr-block-alert")
        self.assertContains(response, "fr-alert")
