import uuid
from decimal import Decimal
from types import SimpleNamespace

from django.test import RequestFactory, SimpleTestCase, TestCase

from numerique_gouv.models import NumeriqueBlogEntryPage, NumeriquePage
from numerique_gouv.templatetags.numerique_filters import (
    first_item_id,
    is_numerique_blog_entry_page,
    numerique_toggle_url_filter,
    replace,
)


class ReplaceFilterTestCase(SimpleTestCase):
    def test_replace_with_default_args(self):
        self.assertEqual(replace("1,5"), "1.5")

    def test_replace_with_custom_args(self):
        self.assertEqual(replace("1.5", ".|,"), "1,5")

    def test_replace_converts_decimal(self):
        self.assertEqual(replace(Decimal("2.25"), ".|,"), "2,25")

    def test_replace_without_match_returns_value(self):
        self.assertEqual(replace("abc", "x|y"), "abc")


# Instantiating a Wagtail page queries the default locale, hence TestCase
class IsNumeriqueBlogEntryPageFilterTestCase(TestCase):
    def test_true_for_numerique_blog_entry_page(self):
        self.assertTrue(is_numerique_blog_entry_page(NumeriqueBlogEntryPage(title="Article")))

    def test_false_for_other_values(self):
        self.assertFalse(is_numerique_blog_entry_page(NumeriquePage(title="Page")))
        self.assertFalse(is_numerique_blog_entry_page(None))


class FirstItemIdFilterTestCase(SimpleTestCase):
    def test_empty_items_returns_none(self):
        self.assertIsNone(first_item_id([]))
        self.assertIsNone(first_item_id(None))

    def test_returns_first_id_without_dashes(self):
        item_id = uuid.UUID("12345678-1234-5678-1234-567812345678")
        items = [SimpleNamespace(id=item_id), SimpleNamespace(id=uuid.uuid4())]
        self.assertEqual(first_item_id(items), "12345678123456781234567812345678")

    def test_works_with_integer_ids(self):
        self.assertEqual(first_item_id([SimpleNamespace(id=42)]), "42")


class NumeriqueToggleUrlFilterTestCase(SimpleTestCase):
    def get_context(self, query="", **extra):
        return {"request": RequestFactory().get(f"/actualites/{query}"), **extra}

    def test_sets_numerique_specific_filters(self):
        tag = SimpleNamespace(slug="ia")
        self.assertEqual(numerique_toggle_url_filter(self.get_context(), page_tag=tag), "?page_tag=ia")

    def test_keeps_other_filters(self):
        area = SimpleNamespace(slug="cloud")
        self.assertEqual(
            numerique_toggle_url_filter(self.get_context("?page_tag=ia"), major_area=area),
            "?page_tag=ia&major_area=cloud",
        )

    def test_removes_active_filter(self):
        tag = SimpleNamespace(slug="ia")
        context = self.get_context("?page_tag=ia", current_page_tag=tag)
        self.assertEqual(numerique_toggle_url_filter(context, page_tag=tag), "")

    def test_still_handles_sites_conformes_filters(self):
        self.assertEqual(numerique_toggle_url_filter(self.get_context(), year=2026), "?year=2026")
