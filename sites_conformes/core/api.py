"""
Wagtail API v2 endpoints, with a stricter validation of field filters.

Wagtail's ``FieldsFilter`` only converts boolean, integer and foreign key values
itself: any other value (dates, decimals…) goes straight to ``queryset.filter()``,
and Django raises a ``ValidationError`` when it is invalid, e.g.
``/api/v2/pages/?first_published_at=2020-04-31``. The API then answers an HTTP 500.

Not handled upstream as of Wagtail 8.1: these classes can be dropped, in favor of
Wagtail's own, once it is.
"""

from django.core.exceptions import ValidationError
from wagtail.api.v2.filters import FieldsFilter as WagtailFieldsFilter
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


class StrictFieldsFilterMixin:
    """
    Replaces Wagtail's FieldsFilter with ours in the filter backends of an API endpoint.
    """

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.filter_backends = [
            FieldsFilter if backend is WagtailFieldsFilter else backend for backend in cls.filter_backends
        ]


class PagesAPIViewSet(StrictFieldsFilterMixin, WagtailPagesAPIViewSet):
    pass


class ImagesAPIViewSet(StrictFieldsFilterMixin, WagtailImagesAPIViewSet):
    pass


class DocumentsAPIViewSet(StrictFieldsFilterMixin, WagtailDocumentsAPIViewSet):
    pass
