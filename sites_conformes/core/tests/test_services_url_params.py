from datetime import MAXYEAR, MINYEAR

from django.core.exceptions import SuspiciousOperation
from django.test import RequestFactory, SimpleTestCase

from sites_conformes.core.services.url_params import InvalidQueryParameter, get_param_int, get_param_year

INVALID_INTEGERS = ["abc", "{{7*7}}", "²", "1 2", "1.0", "0x10"]


class GetParamIntTestCase(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def get_request(self, **params):
        return self.factory.get("/", params)

    def test_missing_param_returns_default(self):
        self.assertIsNone(get_param_int(self.get_request(), "page"))
        self.assertEqual(get_param_int(self.get_request(), "page", default=5), 5)

    def test_empty_param_returns_default(self):
        self.assertIsNone(get_param_int(self.get_request(page=""), "page"))
        self.assertEqual(get_param_int(self.get_request(page=""), "page", default=5), 5)

    def test_valid_values(self):
        for value, expected in [("0", 0), ("42", 42), ("-3", -3), (" 7 ", 7)]:
            with self.subTest(value=value):
                self.assertEqual(get_param_int(self.get_request(page=value), "page"), expected)

    def test_invalid_values_raise(self):
        for value in INVALID_INTEGERS:
            with self.subTest(value=value):
                with self.assertRaisesMessage(InvalidQueryParameter, "Invalid page"):
                    get_param_int(self.get_request(page=value), "page")

    def test_bounds_are_inclusive(self):
        for value in ["1", "5", "10"]:
            with self.subTest(value=value):
                self.assertEqual(
                    get_param_int(self.get_request(page=value), "page", min_value=1, max_value=10),
                    int(value),
                )

    def test_out_of_bounds_values_raise(self):
        for value in ["0", "-1", "11", "99999999999999999999"]:
            with self.subTest(value=value):
                with self.assertRaises(InvalidQueryParameter):
                    get_param_int(self.get_request(page=value), "page", min_value=1, max_value=10)

    def test_min_value_only(self):
        self.assertEqual(get_param_int(self.get_request(page="1000"), "page", min_value=1), 1000)
        with self.assertRaises(InvalidQueryParameter):
            get_param_int(self.get_request(page="0"), "page", min_value=1)

    def test_max_value_only(self):
        self.assertEqual(get_param_int(self.get_request(page="-1000"), "page", max_value=10), -1000)
        with self.assertRaises(InvalidQueryParameter):
            get_param_int(self.get_request(page="11"), "page", max_value=10)

    def test_error_is_a_suspicious_operation(self):
        # Keeps the HTTP 400 response Django gives to any SuspiciousOperation
        self.assertTrue(issubclass(InvalidQueryParameter, SuspiciousOperation))

    def test_default_is_not_checked_against_bounds(self):
        self.assertEqual(get_param_int(self.get_request(), "page", default=0, min_value=1), 0)


class GetParamYearTestCase(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def get_request(self, **params):
        return self.factory.get("/", params)

    def test_missing_or_empty_year_returns_none(self):
        self.assertIsNone(get_param_year(self.get_request()))
        self.assertIsNone(get_param_year(self.get_request(year="")))

    def test_valid_years(self):
        for value in [str(MINYEAR), "2025", str(MAXYEAR)]:
            with self.subTest(year=value):
                self.assertEqual(get_param_year(self.get_request(year=value)), int(value))

    def test_invalid_years_raise(self):
        for value in [*INVALID_INTEGERS, "2025.0", "0", "-1", "10000", "99999999999999999999"]:
            with self.subTest(year=value):
                with self.assertRaisesMessage(InvalidQueryParameter, "Invalid year"):
                    get_param_year(self.get_request(year=value))
