"""
Wagtail API v2 endpoints, with a stricter validation of query parameters.

Wagtail answers an HTTP 500 instead of a 400 to some invalid parameters:

- field filters: ``FieldsFilter`` only converts boolean, integer and foreign key
  values itself. Any other value (dates, decimals…) goes straight to
  ``queryset.filter()``, and Django raises a ``ValidationError`` when it is
  invalid, e.g. ``/api/v2/pages/?first_published_at=2020-04-31``.
- pagination: ``WagtailPagination`` does not bound ``offset`` (nor ``limit`` when
  ``WAGTAILAPI_LIMIT_MAX`` is unset), and the database rejects values that do not
  fit in a 64-bit integer, e.g. ``/api/v2/pages/?offset=999999999999999999999``.

Not handled upstream as of Wagtail 8.1: these classes can be dropped, in favor of
Wagtail's own, once it is.
"""

from django.core.exceptions import ValidationError
from wagtail.api.v2.filters import FieldsFilter as WagtailFieldsFilter
from wagtail.api.v2.pagination import WagtailPagination as BaseWagtailPagination
from wagtail.api.v2.utils import BadRequestError
from wagtail.api.v2.views import PagesAPIViewSet as WagtailPagesAPIViewSet
from wagtail.documents.api.v2.views import DocumentsAPIViewSet as WagtailDocumentsAPIViewSet
from wagtail.images.api.v2.views import ImagesAPIViewSet as WagtailImagesAPIViewSet


class FieldsFilter(WagtailFieldsFilter):
    """
    Answers HTTP 400 instead of 500 when a field filter value cannot be converted.
    """

    def filter_queryset(self, request, queryset, view):
        try:
            return super().filter_queryset(request, queryset, view)
        except ValidationError as e:
            raise BadRequestError("field filter error. %s" % "; ".join(e.messages)) from e


# Largest OFFSET / LIMIT accepted by PostgreSQL (bigint) and SQLite
MAX_PAGINATION_VALUE = 2**63 - 1


class WagtailPagination(BaseWagtailPagination):
    """
    Answers HTTP 400 instead of 500 when ``offset`` or ``limit`` overflows the database.
    """

    def paginate_queryset(self, queryset, request, view=None):
        for name in ("offset", "limit"):
            try:
                value = int(request.GET.get(name, 0))
            except ValueError:
                continue  # Reported by Wagtail's own validation
            if value > MAX_PAGINATION_VALUE:
                raise BadRequestError("%s cannot be higher than %d" % (name, MAX_PAGINATION_VALUE))
        return super().paginate_queryset(queryset, request, view)


class StrictQueryParamsMixin:
    """
    Replaces Wagtail's FieldsFilter and pagination with ours in an API endpoint.
    """

    pagination_class = WagtailPagination

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.filter_backends = [
            FieldsFilter if backend is WagtailFieldsFilter else backend for backend in cls.filter_backends
        ]


class PagesAPIViewSet(StrictQueryParamsMixin, WagtailPagesAPIViewSet):
    pass


class ImagesAPIViewSet(StrictQueryParamsMixin, WagtailImagesAPIViewSet):
    pass


class DocumentsAPIViewSet(StrictQueryParamsMixin, WagtailDocumentsAPIViewSet):
    pass
