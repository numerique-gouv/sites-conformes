from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import RequestFactory, override_settings
from django.utils import translation

from sites_conformes.core.services.demo_sites import get_permission
from sites_conformes.core.tests.base import MonositeTestCase, MultisiteTestCase
from sites_conformes.dashboard.wagtail_hooks import register_site_menu_item


def make_request(user):
    request = RequestFactory().get("/")
    request.user = user
    return request


class MonositeSiteMenuItemTestCase(MonositeTestCase):
    def setUp(self):
        super().setUp()
        self.item = register_site_menu_item()
        self.request = make_request(self.users["moderateur-a"])

    def test_links_to_the_default_site(self):
        self.assertTrue(self.item.is_shown(self.request))
        self.assertEqual(self.item.render_component(self.request).url, self.site_a.root_page.full_url)

    @override_settings(SF_SHOW_SITE_MENU_ITEM=False)
    def test_hidden_when_setting_is_false(self):
        self.assertFalse(self.item.is_shown(self.request))

    def test_label_is_translated(self):
        with translation.override("fr"):
            self.assertEqual(str(self.item.label), "Voir le site")


class MultisiteSiteMenuItemTestCase(MultisiteTestCase):
    def setUp(self):
        super().setUp()
        self.item = register_site_menu_item()

    def test_links_to_the_site_of_the_moderator_of_site_b(self):
        request = make_request(self.users["moderateur-b"])
        self.assertTrue(self.item.is_shown(request))
        self.assertEqual(self.item.render_component(request).url, self.site_b.root_page.full_url)

    def test_hidden_for_a_user_without_site(self):
        group = Group.objects.create(name="Accès à l’administration")
        group.permissions.add(get_permission("wagtailadmin.access_admin"))
        user = get_user_model().objects.create(username="sans-site")
        user.groups.add(group)
        self.assertFalse(self.item.is_shown(make_request(user)))
