from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from wagtail.api.v2.filters import FieldsFilter as WagtailFieldsFilter
from wagtail.models import Page
from wagtail.rich_text import RichText
from wagtail.test.utils import WagtailPageTestCase

from sites_conformes.core.api import (
    DocumentsAPIViewSet,
    FieldsFilter,
    ImagesAPIViewSet,
    PagesAPIViewSet,
    WagtailPagination,
)
from sites_conformes.core.models import ContentPage

User = get_user_model()


class APITestCase(WagtailPageTestCase):
    def setUp(self):
        home_page = Page.objects.get(slug="home")
        self.admin = User.objects.create_superuser("test", "test@test.test", "pass")
        self.admin.save()

        self.lorem_raw = "<p>Lorem ipsum dolor sit amet, consectetur adipiscing elit.</p>"
        lorem_body = []
        lorem_body.append(("paragraph", RichText(self.lorem_raw)))

        self.content_page = home_page.add_child(
            instance=ContentPage(title="Sample page", slug="content-page", owner=self.admin, body=lorem_body)
        )
        self.content_page.save()

    def test_published_page_api_is_visible(self):
        url = reverse("wagtailapi:pages:detail", kwargs={"pk": self.content_page.id})
        response = self.client.get(url)

        self.assertEqual(self.lorem_raw, response.json()["body"][0]["value"])

    def test_draft_page_api_is_not_visible(self):
        self.content_page.live = False
        self.content_page.save()
        url = reverse("wagtailapi:pages:detail", kwargs={"pk": self.content_page.id})
        response = self.client.get(url)

        self.assertEqual({"message": "No Page matches the given query."}, response.json())

    def test_invalid_date_filter_is_a_bad_request(self):
        url = reverse("wagtailapi:pages:listing")
        for value in ["2020-04-31", "abc"]:
            with self.subTest(value=value):
                response = self.client.get(url, {"first_published_at": value})

                self.assertEqual(response.status_code, 400)
                self.assertIn("field filter error", response.json()["message"])

    def test_valid_date_filter_is_accepted(self):
        url = reverse("wagtailapi:pages:listing")
        response = self.client.get(url, {"first_published_at": "2020-04-30T00:00:00+00:00"})

        self.assertEqual(response.status_code, 200)

    def test_strict_query_params_are_used_by_all_endpoints(self):
        for viewset in [PagesAPIViewSet, ImagesAPIViewSet, DocumentsAPIViewSet]:
            with self.subTest(viewset=viewset.__name__):
                self.assertIn(FieldsFilter, viewset.filter_backends)
                self.assertNotIn(WagtailFieldsFilter, viewset.filter_backends)
                self.assertIs(viewset.pagination_class, WagtailPagination)

    def test_offset_overflowing_the_database_is_a_bad_request(self):
        url = reverse("wagtailapi:pages:listing")
        response = self.client.get(url, {"offset": "999999999999999999999999999999"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["message"], "offset cannot be higher than 9223372036854775807")

    @override_settings(WAGTAILAPI_LIMIT_MAX=None)
    def test_limit_overflowing_the_database_is_a_bad_request(self):
        url = reverse("wagtailapi:pages:listing")
        response = self.client.get(url, {"limit": "999999999999999999999999999999"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["message"], "limit cannot be higher than 9223372036854775807")

    def test_large_offset_returns_an_empty_page(self):
        url = reverse("wagtailapi:pages:listing")
        response = self.client.get(url, {"offset": "9223372036854775807"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"], [])
