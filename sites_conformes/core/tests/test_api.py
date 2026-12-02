from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from django.urls import reverse
from wagtail.images import get_image_model
from wagtail.images.tests.utils import get_test_image_file
from wagtail.models import Page
from wagtail.rich_text import RichText
from wagtail.test.utils import WagtailPageTestCase

from config.api import build_api_router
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

    def test_files_are_not_exposed_by_default(self):
        for endpoint in ["images", "documents"]:
            with self.subTest(endpoint=endpoint):
                response = self.client.get(f"/api/v2/{endpoint}/")
                self.assertEqual(response.status_code, 404)

    def test_page_with_an_image_is_served_without_the_images_endpoint(self):
        image = get_image_model().objects.create(title="Sample image", file=get_test_image_file())
        self.content_page.header_image = image
        self.content_page.save()

        response = self.client.get(reverse("wagtailapi:pages:detail", kwargs={"pk": self.content_page.id}))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["header_image"]["id"], image.pk)


class APIRouterTestCase(SimpleTestCase):
    def endpoints(self, expose_files):
        return set(build_api_router(expose_files=expose_files)._endpoints)

    def test_only_pages_are_registered_without_files(self):
        self.assertEqual(self.endpoints(expose_files=False), {"pages"})

    def test_files_are_registered_on_request(self):
        self.assertEqual(self.endpoints(expose_files=True), {"pages", "images", "documents"})
