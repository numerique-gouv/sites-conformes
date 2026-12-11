from django.core.exceptions import SuspiciousOperation
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase
from wagtail.test.utils import WagtailPageTestCase

from sites_conformes.core.middleware import RejectNullCharactersMiddleware


class RejectNullCharactersMiddlewareTestCase(SimpleTestCase):
    def run_middleware(self, path):
        middleware = RejectNullCharactersMiddleware(lambda request: HttpResponse("ok"))
        return middleware(RequestFactory().get(path))

    def test_regular_request_is_passed_through(self):
        response = self.run_middleware("/page/?site=example.com&tag=a&tag=b")
        self.assertEqual(response.content, b"ok")

    def test_null_character_is_rejected(self):
        paths = [
            "/page/?site=example.com%00",
            "/page/?tag=a&tag=b%00",
            "/page/?site%00=example.com",
            "/page%00/",
        ]
        for path in paths:
            with self.subTest(path=path):
                with self.assertRaises(SuspiciousOperation):
                    self.run_middleware(path)


class RejectNullCharactersResponsesTestCase(WagtailPageTestCase):
    def test_null_character_returns_bad_request(self):
        for path in ["/api/v2/pages/?limit=1&site=example.com%00", "/%00/"]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 400)

    def test_api_without_null_character_still_works(self):
        response = self.client.get("/api/v2/pages/?limit=1")
        self.assertEqual(response.status_code, 200)
