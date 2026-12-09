from django.conf import settings
from django.test import override_settings
from wagtail.models import Page
from wagtail.test.utils import WagtailPageTestCase

from sites_conformes.core.models import ContentPage


class MetaGeneratorTestCase(WagtailPageTestCase):
    def setUp(self):
        home_page = Page.objects.get(slug="home")
        self.content_page = home_page.add_child(instance=ContentPage(title="Page de test", slug="test-page"))
        self.content_page.save()

    def get(self, **extra):
        return self.client.get(self.content_page.get_url(), **extra)

    @override_settings(SF_META_GENERATOR_NAME="Mon générateur")
    def test_uses_configured_name(self):
        self.assertContains(self.get(), '<meta name="generator" content="Mon générateur" />', html=True)
        self.assertContains(
            self.get(HTTP_SEC_FETCH_DEST="iframe"),
            '<meta name="generator" content="Mon générateur — Embedded mode" />',
            html=True,
        )

    @override_settings()
    def test_defaults_to_sites_conformes_when_setting_is_missing(self):
        del settings.SF_META_GENERATOR_NAME
        self.assertContains(self.get(), '<meta name="generator" content="Sites Conformes" />', html=True)

    @override_settings(SF_META_GENERATOR_NAME="")
    def test_empty_name_removes_the_tag(self):
        self.assertNotContains(self.get(), 'name="generator"')
        self.assertNotContains(self.get(HTTP_SEC_FETCH_DEST="iframe"), 'name="generator"')
