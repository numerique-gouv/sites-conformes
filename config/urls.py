from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.http import Http404
from django.urls import include, path, re_path
from django.views.defaults import page_not_found, server_error
from django.views.generic.base import RedirectView, TemplateView
from django.views.i18n import JavaScriptCatalog
from django.views.static import serve
from sites_conformes.proconnect import urls as oidc_urls
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.contrib.sitemaps.views import sitemap
from wagtail.documents import urls as wagtaildocs_urls

from config.api import api_router


def tags_not_found(request, *args, **kwargs):
    raise Http404


urlpatterns = [
    path("sitemap.xml", sitemap, name="xml_sitemap"),
    path(settings.WAGTAILADMIN_PATH, include(wagtailadmin_urls)),
    path("documents/", include(wagtaildocs_urls)),
    path("api/v2/", api_router.urls),
    path("favicon.ico", RedirectView.as_view(url="/static/dsfr/dist/favicon/favicon.ico", permanent=True)),
    path(
        "robots.txt",
        TemplateView.as_view(template_name="sites_conformes_core/robots.txt", content_type="text/plain"),
    ),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# `static()` only serves media files when DEBUG is on: the end-to-end tests run with DEBUG off
# but still need the uploaded images (see config/settings_test.py)
if getattr(settings, "SERVE_MEDIA", False) and not settings.DEBUG:
    urlpatterns += [
        re_path(rf"^{settings.MEDIA_URL.lstrip('/')}(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]

# Only add this on a dev machine, outside of tests
if not settings.TESTING and settings.DEBUG and "localhost" in settings.HOST_URL:
    urlpatterns += (path("__debug__/", include("debug_toolbar.urls")),)

if settings.PROCONNECT_ACTIVATED:
    urlpatterns += [
        path("oidc/", include(oidc_urls)),
    ]

if settings.DEBUG or settings.TESTING:
    urlpatterns += i18n_patterns(
        path("404/", page_not_found, kwargs={"exception": Exception("Page not Found")}),
        path("500/", server_error),
        prefix_default_language=False,
    )

if settings.SENTRY_USE_DEBUG_URL:

    def trigger_error(request):
        _division_by_zero = 1 / 0

    urlpatterns += [
        path("sentry-debug/", trigger_error, name="sentry_debug"),  # type: ignore
    ]

urlpatterns += i18n_patterns(
    path("jsi18n/", JavaScriptCatalog.as_view(), name="javascript-catalog"),
    # The Sites Conformes tags pages need a `tags` field on the content page model, which NumeriquePage
    # has not: answer 404 instead of crashing, until such a field is no longer necessary
    path("tags/", tags_not_found),
    path("tags/<str:tag>/", tags_not_found),
    path("", include("sites_conformes.core.urls")),
    prefix_default_language=False,
)
