from django.test import override_settings

from numerique_gouv.models import NumeriquePage
from numerique_gouv.tests.base import NumeriqueTestCase


class TagsPagesTestCase(NumeriqueTestCase):
    def test_tags_list_is_not_found(self):
        # NumeriquePage has no `tags` field: the Sites Conformes tags pages would crash
        self.assertEqual(self.client.get("/tags/").status_code, 404)

    def test_tag_page_is_not_found(self):
        self.assertEqual(self.client.get("/tags/ia/").status_code, 404)

    def test_numerique_page_cannot_contain_the_upstream_catalog(self):
        self.assertNotIn("sites_conformes_core.CatalogIndexPage", NumeriquePage.subpage_types)


class PublicCacheTestCase(NumeriqueTestCase):
    def setUp(self):
        super().setUp()
        self.page = self.add_page(self.home, NumeriquePage, title="Page", slug="page")

    def test_disabled_by_default(self):
        response = self.client.get(self.page.url)
        self.assertNotIn("public", response.get("Cache-Control", ""))

    @override_settings(SF_PUBLIC_CACHE_MAX_AGE=300)
    def test_anonymous_pages_are_public(self):
        response = self.client.get(self.page.url)
        self.assertIn("public", response["Cache-Control"])
        self.assertIn("max-age=300", response["Cache-Control"])

    @override_settings(SF_PUBLIC_CACHE_MAX_AGE=300)
    def test_logged_in_pages_are_private(self):
        self.client.force_login(self.admin)
        response = self.client.get(self.page.url)
        self.assertIn("private", response["Cache-Control"])
