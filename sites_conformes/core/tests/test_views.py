from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.urls import reverse
from wagtail.models import Page, PageViewRestriction
from wagtail.test.utils import WagtailPageTestCase

from sites_conformes.core.models import (
    CatalogIndexPage,
    CmsDsfrConfig,
    ContentPage,
    Tag,
)
from sites_conformes.core.services.accessors import get_or_create_content_page

User = get_user_model()


class ContentPageTestCase(WagtailPageTestCase):
    def setUp(self):
        home_page = Page.objects.get(slug="home")
        self.admin = User.objects.create_superuser("test", "test@test.test", "pass")
        self.admin.save()
        self.public_content_page = home_page.add_child(
            instance=ContentPage(
                title="Page de contenu publique",
                slug="public-content-page",
                owner=self.admin,
            )
        )
        self.public_content_page.save()
        self.private_content_page = get_or_create_content_page(
            "private-content-page",
            title="Page de contenu privée",
            body=[("subpageslist", None)],
            parent_page=home_page,
            restriction_type="login",
        )
        self.private_content_page.save()

    def test_content_page_is_renderable(self):
        self.assertPageIsRenderable(self.public_content_page)

    def test_a_site_template_can_fill_the_after_body_block(self):
        # A site extends the content page template instead of copying it.
        templates = settings.TEMPLATES[0]
        test_templates = Path(__file__).parent / "templates"
        with (
            self.settings(TEMPLATES=[{**templates, "DIRS": [*templates["DIRS"], test_templates]}]),
            patch.object(ContentPage, "template", "content_page_after_body.html"),
        ):
            response = self.client.get(self.public_content_page.url)

        self.assertContains(response, "<p>coucou</p>", html=True)

    def test_content_page_has_minimal_content(self):
        response = self.client.get(self.public_content_page.url)
        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "<title>Page de contenu publique — Titre du site</title>",
        )

    def test_public_content_page_is_in_the_site_map(self):
        url = reverse("readable_sitemap")
        response = self.client.get(url)

        self.assertContains(
            response,
            """<a href="/public-content-page/">Page de contenu publique</a>""",
        )

    def test_private_content_page_is_not_rendered_when_logged_out(self):
        response = self.client.get(self.private_content_page.url)
        self.assertEqual(response.status_code, 302)

    def test_private_content_page_is_not_in_the_site_map_when_logged_out(self):
        url = reverse("readable_sitemap")
        response = self.client.get(url)

        self.assertNotContains(
            response,
            """<a href="/private-content-page/">Page de contenu privée</a>""",
        )

    def test_private_content_page_is_in_the_site_map_when_logged_in(self):
        self.client.login(username="test", password="pass")
        url = reverse("readable_sitemap")
        response = self.client.get(url)

        self.assertContains(
            response,
            """<a href="/private-content-page/">Page de contenu privée</a>""",
        )

    def test_excluded_page_is_not_in_readable_sitemap(self):
        home_page = Page.objects.get(slug="home")
        excluded_page = home_page.add_child(
            instance=ContentPage(
                title="Page exclue du plan du site",
                slug="excluded-page",
                owner=self.admin,
                exclude_from_sitemap=True,
            )
        )
        excluded_page.save()

        url = reverse("readable_sitemap")
        response = self.client.get(url)

        self.assertNotContains(
            response,
            """<a href="/excluded-page/">Page exclue du plan du site</a>""",
        )

        # Re-including the page restores it in the readable sitemap
        excluded_page.exclude_from_sitemap = False
        excluded_page.save()
        response = self.client.get(url)
        self.assertContains(
            response,
            """<a href="/excluded-page/">Page exclue du plan du site</a>""",
        )

    def test_excluded_page_is_not_in_xml_sitemap(self):
        home_page = Page.objects.get(slug="home")
        excluded_page = home_page.add_child(
            instance=ContentPage(
                title="Page exclue du sitemap XML",
                slug="excluded-xml-page",
                owner=self.admin,
                exclude_from_sitemap=True,
            )
        )
        excluded_page.save()

        url = reverse("xml_sitemap")
        response = self.client.get(url)

        self.assertNotContains(response, "/excluded-xml-page/")

        # Re-including the page restores it in the XML sitemap
        excluded_page.exclude_from_sitemap = False
        excluded_page.save()
        response = self.client.get(url)
        self.assertContains(response, "/excluded-xml-page/")

    def test_excluded_page_has_noindex_meta_tag(self):
        home_page = Page.objects.get(slug="home")
        excluded_page = home_page.add_child(
            instance=ContentPage(
                title="Page avec noindex",
                slug="noindex-page",
                owner=self.admin,
                exclude_from_sitemap=True,
            )
        )
        excluded_page.save()

        response = self.client.get(excluded_page.url)
        self.assertContains(response, '<meta name="robots" content="noindex" />')

        # Re-including the page removes the noindex meta tag
        excluded_page.exclude_from_sitemap = False
        excluded_page.save()
        response = self.client.get(excluded_page.url)
        self.assertNotContains(response, '<meta name="robots" content="noindex"')

    def test_normal_page_does_not_have_noindex_meta_tag(self):
        response = self.client.get(self.public_content_page.url)
        self.assertNotContains(response, '<meta name="robots" content="noindex"')

    def test_public_content_page_is_in_xml_sitemap(self):
        url = reverse("xml_sitemap")
        response = self.client.get(url)
        self.assertContains(response, "/public-content-page/")

    def test_exclude_from_sitemap_defaults_to_false(self):
        self.assertFalse(self.public_content_page.exclude_from_sitemap)

    def test_excluded_page_with_children_is_not_in_readable_sitemap(self):
        home_page = Page.objects.get(slug="home")
        excluded_parent = home_page.add_child(
            instance=ContentPage(
                title="Parent exclu",
                slug="excluded-parent",
                owner=self.admin,
                exclude_from_sitemap=True,
            )
        )
        excluded_parent.add_child(
            instance=ContentPage(
                title="Enfant de parent exclu",
                slug="child-of-excluded",
                owner=self.admin,
            )
        )
        url = reverse("readable_sitemap")
        response = self.client.get(url)
        self.assertNotContains(
            response,
            """<a href="/excluded-parent/">Parent exclu</a>""",
        )
        # Children are also hidden because the recursive include is inside the exclusion check
        self.assertNotContains(
            response,
            """<a href="/excluded-parent/child-of-excluded/">Enfant de parent exclu</a>""",
        )


class GroupRestrictedPageTestCase(WagtailPageTestCase):
    def setUp(self):
        home_page = Page.objects.get(slug="home")
        self.page = get_or_create_content_page(
            "group-restricted-page",
            title="Page réservée aux modérateurs",
            body=[],
            parent_page=home_page,
            restriction_type=PageViewRestriction.GROUPS,
        )
        self.moderators = Group.objects.get(name="Moderators")
        PageViewRestriction.objects.get(page=self.page).groups.add(self.moderators)

    def test_logged_in_user_outside_the_group_gets_a_403(self):
        # An editor can access the admin: a login redirect would send them back here, in a loop.
        editor = User.objects.create_user("editeur", "editeur@test.test", "pass")
        editor.groups.add(Group.objects.get(name="Editors"))
        self.client.force_login(editor)

        response = self.client.get(self.page.url)

        self.assertEqual(response.status_code, 403)

    def test_group_member_can_view_the_page(self):
        moderator = User.objects.create_user("moderateur", "moderateur@test.test", "pass")
        moderator.groups.add(self.moderators)
        self.client.force_login(moderator)

        response = self.client.get(self.page.url)

        self.assertEqual(response.status_code, 200)

    def test_superuser_can_view_the_page(self):
        self.client.force_login(User.objects.create_superuser("admin", "admin@test.test", "pass"))

        response = self.client.get(self.page.url)

        self.assertEqual(response.status_code, 200)

    def test_anonymous_visitor_is_redirected_to_login(self):
        response = self.client.get(self.page.url)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(settings.WAGTAIL_FRONTEND_LOGIN_URL))


class ConfigTestCase(WagtailPageTestCase):
    def setUp(self):
        home = Page.objects.get(slug="home")
        self.admin = User.objects.create_superuser("test", "test@test.test", "pass")
        self.admin.save()
        self.content_page = home.add_child(
            instance=ContentPage(
                title="Page de contenu",
                slug="content-page",
                owner=self.admin,
            )
        )
        self.content_page.save()

        self.config, _created = CmsDsfrConfig.objects.update_or_create(
            site_id=1,
            defaults={
                "site_title": "Site title",
                "site_tagline": "Site tagline",
                "header_brand": "République française",
                "header_brand_html": "République<br />française",
                "footer_brand": "République française",
                "footer_brand_html": "République<br />française",
                "footer_description": "Site <b>description</b>.",
            },
        )
        self.config.save()

    def test_header_brand_block_uses_conf(self):
        url = self.content_page.url
        response = self.client.get(url)

        self.assertInHTML(
            """<p class="fr-logo">République<br />française</p>""",
            response.content.decode(),
        )

    def test_footer_brand_block_uses_conf(self):
        url = self.content_page.url
        response = self.client.get(url)

        self.assertInHTML(
            """<div class="fr-footer__brand fr-enlarge-link">
                    <a id="footer-operator"
                    href="/"
                    title="Retourner à l’accueil - Site title - République française">
                    <p class="fr-logo">
                        République<br />française
                    </p>
                </a>
            </div>""",
            response.content.decode(),
        )

    def test_header_title_block_uses_conf(self):
        url = self.content_page.url
        response = self.client.get(url)

        self.assertInHTML(
            """<div class="fr-header__service">
                <a href="/" title="Accueil — Site title">
                    <p class="fr-header__service-title">Site title</p>
                </a>
                <p class="fr-header__service-tagline">Site tagline</p>
            </div>""",
            response.content.decode(),
        )

    def test_notice_is_not_set_by_default(self):
        url = self.content_page.url
        response = self.client.get(url)

        self.assertNotContains(
            response,
            "fr-notice__body",
        )

    def test_notice_can_be_set(self):
        self.config.notice_title = "Ceci est une information <b>importante</b> et <i>temporaire</i>."
        self.config.save()

        url = self.content_page.url
        response = self.client.get(url)

        self.assertContains(response, self.config.notice_title)

    def test_beta_tag_is_not_set_by_default(self):
        url = self.content_page.url
        response = self.client.get(url)

        self.assertNotContains(
            response,
            '<span class="fr-badge fr-badge--sm fr-badge--green-emeraude">BETA</span>',
        )

    def test_beta_tag_can_be_set(self):
        self.config.beta_tag = True
        self.config.save()

        url = self.content_page.url
        response = self.client.get(url)

        self.assertContains(
            response,
            '<span class="fr-badge fr-badge--sm fr-badge--green-emeraude">BETA</span>',
        )

    def test_footer_description_uses_conf(self):
        url = self.content_page.url
        response = self.client.get(url)

        self.config.refresh_from_db()

        self.assertContains(response, self.config.footer_description)


class CatalogIndexPageTestCase(WagtailPageTestCase):
    def setUp(self):
        home = Page.objects.get(slug="home")
        self.admin = User.objects.create_superuser("test", "test@test.test", "pass")
        self.admin.save()
        self.catalog_index_page = home.add_child(
            instance=CatalogIndexPage(
                title="Index de catalogue",
                slug="catalog-index",
                owner=self.admin,
            )
        )
        self.catalog_index_page.save()

        # Create tags
        self.tag1 = Tag.objects.create(name="Tag 1", slug="tag-1")
        self.tag2 = Tag.objects.create(name="Tag 2", slug="tag-2")

        # Create entries
        self.entry1 = self.catalog_index_page.add_child(
            instance=ContentPage(title="Entrée 1", slug="entry-1", owner=self.admin)
        )
        self.entry1.tags.add(self.tag1)
        self.entry1.save()

        self.entry2 = self.catalog_index_page.add_child(
            instance=ContentPage(title="Entrée 2", slug="entry-2", owner=self.admin)
        )
        self.entry2.tags.add(self.tag2)
        self.entry2.save()

        self.entry3 = self.catalog_index_page.add_child(
            instance=ContentPage(title="Entrée 3", slug="entry-3", owner=self.admin)
        )
        self.entry3.tags.add(self.tag1, self.tag2)
        self.entry3.save()

        self.entry4 = self.catalog_index_page.add_child(
            instance=ContentPage(title="Entrée 4", slug="entry-4", owner=self.admin)
        )
        self.entry4.save()

    def test_catalog_index_page_tags_list(self):
        response = self.client.get(self.catalog_index_page.url + "tags/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["sorted_tags"].keys()), ["T"])
        self.assertEqual([t.slug for t in response.context["sorted_tags"]["T"]], ["tag-1", "tag-2"])

    def test_catalog_index_page_is_renderable(self):
        self.assertPageIsRenderable(self.catalog_index_page)

    def test_catalog_index_page_has_minimal_content(self):
        url = self.catalog_index_page.url
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        self.assertInHTML(
            "<title>Index de catalogue — Titre du site</title>",
            response.content.decode(),
        )

        self.assertContains(response, "Entrée 1")
        self.assertContains(response, "Entrée 2")
        self.assertContains(response, "Entrée 3")
        self.assertContains(response, "Entrée 4")

    def test_single_filter(self):
        self.catalog_index_page.filter_selection = CatalogIndexPage.SINGLE_FILTER
        self.catalog_index_page.save()

        url = self.catalog_index_page.url + "?tag=tag-1"
        response = self.client.get(url)

        self.assertContains(response, "Entrée 1")
        self.assertNotContains(response, "Entrée 2")
        self.assertContains(response, "Entrée 3")
        self.assertNotContains(response, "Entrée 4")

    def test_single_filter_can_be_unselected(self):
        self.catalog_index_page.filter_selection = CatalogIndexPage.SINGLE_FILTER
        self.catalog_index_page.save()

        url = self.catalog_index_page.url + "?tag=tag-1"
        response = self.client.get(url)

        self.assertEqual(response.context["current_tag"], self.tag1)

        # Clicking the already-selected tag again must remove it from the URL
        # (toggle_url_filter relies on "current_tag" to detect this), instead
        # of re-adding it and leaving the filter/results unchanged.
        self.assertNotContains(response, 'href="?tag=tag-1#posts-list"')

    def test_multiple_filter_and(self):
        self.catalog_index_page.filter_selection = CatalogIndexPage.MULTIPLE_FILTERS
        self.catalog_index_page.multiple_filter_operator = CatalogIndexPage.AND_OPERATOR
        self.catalog_index_page.save()

        url = self.catalog_index_page.url + "?tag=tag-1&tag=tag-2"
        response = self.client.get(url)

        self.assertNotContains(response, "Entrée 1")
        self.assertNotContains(response, "Entrée 2")
        self.assertContains(response, "Entrée 3")
        self.assertNotContains(response, "Entrée 4")

    def test_multiple_filter_or(self):
        self.catalog_index_page.filter_selection = CatalogIndexPage.MULTIPLE_FILTERS
        self.catalog_index_page.multiple_filter_operator = CatalogIndexPage.OR_OPERATOR
        self.catalog_index_page.save()

        url = self.catalog_index_page.url + "?tag=tag-1&tag=tag-2"
        response = self.client.get(url)

        self.assertContains(response, "Entrée 1")
        self.assertContains(response, "Entrée 2")
        self.assertContains(response, "Entrée 3")
        self.assertNotContains(response, "Entrée 4")

    def test_no_filter(self):
        url = self.catalog_index_page.url
        response = self.client.get(url)

        self.assertContains(response, "Entrée 1")
        self.assertContains(response, "Entrée 2")
        self.assertContains(response, "Entrée 3")
        self.assertContains(response, "Entrée 4")


class ErrorPagesTestCase(TestCase):
    def test_403_error_page(self):
        response = self.client.get("/403/")
        self.assertEqual(response.status_code, 403)
        self.assertInHTML(
            "<title>Erreur 403 — Accès refusé — Titre du site</title>",
            response.content.decode(),
        )
        self.assertNotContains(response, "fr-alert", status_code=403)

    def test_403_csrf_simulated_page(self):
        response = self.client.get("/403-csrf/")
        self.assertEqual(response.status_code, 403)
        self.assertInHTML(
            "<title>Erreur 403 — Accès refusé — Titre du site</title>",
            response.content.decode(),
        )
        self.assertContains(response, "fr-alert", status_code=403)
        self.assertContains(response, "Cause de l’erreur : CSRF cookie not set.", status_code=403)

    def test_403_on_real_csrf_failure(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post("/403/")
        self.assertEqual(response.status_code, 403)
        self.assertInHTML(
            "<title>Erreur 403 — Accès refusé — Titre du site</title>",
            response.content.decode(),
        )
        self.assertContains(response, "CSRF cookie not set.", status_code=403)

    def test_404_error_page(self):
        response = self.client.get("/404/")
        self.assertEqual(response.status_code, 404)
        self.assertInHTML(
            "<title>Erreur 404 — Page non trouvée — Titre du site</title>",
            response.content.decode(),
        )

    def test_500_error_page(self):
        response = self.client.get("/500/")
        self.assertEqual(response.status_code, 500)
        # Site settings are not available in a error 500 page so the site title is not there
        self.assertInHTML(
            "<title>Erreur 500 — Erreur inattendue</title>",
            response.content.decode(),
        )


class FollowBlockAriaLabelTestCase(WagtailPageTestCase):
    def setUp(self):
        home_page = Page.objects.get(slug="home")
        self.content_page = home_page.add_child(instance=ContentPage(title="Page de test", slug="follow-block-test"))
        self.config = CmsDsfrConfig.objects.get_or_create(site_id=home_page.get_site().id)[0]
        self.config.newsletter_description = ""
        self.config.newsletter_url = ""
        self.config.save()

    def _enable_newsletter(self):
        self.config.newsletter_description = "Description"
        self.config.newsletter_url = "https://example.com/newsletter"
        self.config.save()

    def _enable_social(self):
        self.config.social_media_items.create(title="Mastodon", url="https://example.com/mastodon")
        self.config.save()

    def _assert_aria_label(self, label):
        response = self.client.get(self.content_page.url)
        self.assertRegex(
            response.content.decode(),
            rf'<aside id="cmsfr-block-follow"\s+aria-label="{label}">',
        )

    def test_label_with_newsletter_and_social(self):
        self._enable_newsletter()
        self._enable_social()
        self._assert_aria_label("Lettre d’information et réseaux sociaux")

    def test_label_with_newsletter_only(self):
        self._enable_newsletter()
        self._assert_aria_label("Lettre d’information")

    def test_label_with_social_only(self):
        self._enable_social()
        self._assert_aria_label("Réseaux sociaux")

    def test_no_aside_when_block_is_empty(self):
        response = self.client.get(self.content_page.url)
        self.assertNotContains(response, "cmsfr-block-follow")
