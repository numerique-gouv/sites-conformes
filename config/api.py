from django.conf import settings
from wagtail.api.v2.router import WagtailAPIRouter
from wagtail.api.v2.views import PagesAPIViewSet
from wagtail.documents.api.v2.views import DocumentsAPIViewSet
from wagtail.images.api.v2.views import ImagesAPIViewSet


def build_api_router(expose_files: bool) -> WagtailAPIRouter:
    """
    Build the router of the public content API.

    The images and documents endpoints list every uploaded file, including those not used on any
    published page, so they are only registered on request.
    """
    router = WagtailAPIRouter("wagtailapi")
    router.register_endpoint("pages", PagesAPIViewSet)

    if expose_files:
        router.register_endpoint("images", ImagesAPIViewSet)
        router.register_endpoint("documents", DocumentsAPIViewSet)

    return router


api_router = build_api_router(expose_files=settings.SF_API_EXPOSE_FILES)
