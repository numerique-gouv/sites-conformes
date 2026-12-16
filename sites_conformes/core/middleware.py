import logging

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.middleware.csp import ContentSecurityPolicyMiddleware
from django.utils.cache import patch_cache_control, patch_vary_headers

from sites_conformes.core.models import CmsDsfrConfig
from sites_conformes.core.services.url_params import InvalidQueryParameter

logger = logging.getLogger(__name__)

# Sec-Fetch-Dest values indicating the document is loaded inside a frame.
# The header is sent by Chrome 80+, Firefox 90+ and Safari 16.4+. Older
# browsers never send it and always get the standalone template, even when
# embedded (graceful degradation: the page still renders, with full chrome).
_FRAME_FETCH_DESTS = ("iframe", "frame")


class NoIndexMiddleware:
    """
    Ask search engines not to index anything served by this instance.

    Enabled with the ``SF_NOINDEX`` setting. The header is used rather than
    ``robots.txt`` because a ``Disallow`` rule blocks crawling, not indexing,
    and would prevent crawlers from reading the directive.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        if settings.SF_NOINDEX:
            response.headers["X-Robots-Tag"] = "noindex, nofollow"
        return response


class PublicCacheMiddleware:
    """
    Let browsers and the CDN cache pages served to anonymous visitors.

    Enabled with the ``SF_PUBLIC_CACHE_MAX_AGE`` setting (in seconds). Only
    successful ``GET``/``HEAD`` responses get ``Cache-Control: public``, and
    never when:

    - the request carries a session (logged-in user, password-protected page,
      pending messages): these responses get ``Cache-Control: private``,
    - the response sets a cookie (CSRF token of a form, new session): a shared
      cache would hand it to every visitor,
    - the response already has a ``Cache-Control`` header (static files…),
    - the request targets the admin.

    ``Cookie`` is removed from the ``Vary`` header of cacheable responses:
    ``SessionMiddleware`` adds it as soon as the session is read (e.g. through
    ``request.user``), which keeps most CDNs from caching the page. Without a
    session nor a cookie set, the page is the same for every anonymous
    visitor. A logged-in user may therefore get the anonymous version from the
    CDN, for at most ``SF_PUBLIC_CACHE_MAX_AGE`` seconds.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)

        max_age = getattr(settings, "SF_PUBLIC_CACHE_MAX_AGE", 0)
        if max_age <= 0 or response.has_header("Cache-Control"):
            return response

        if settings.SESSION_COOKIE_NAME in request.COOKIES:
            patch_cache_control(response, private=True)
        elif self._is_cacheable(request, response):
            patch_cache_control(response, public=True, max_age=max_age)
            self._remove_vary_cookie(response)

        return response

    @staticmethod
    def _is_cacheable(request: HttpRequest, response: HttpResponse) -> bool:
        return (
            request.method in ("GET", "HEAD")
            and response.status_code == 200
            and not response.cookies
            and not request.path_info.lstrip("/").startswith(settings.WAGTAILADMIN_PATH.lstrip("/"))
        )

    @staticmethod
    def _remove_vary_cookie(response: HttpResponse) -> None:
        if not response.has_header("Vary"):
            return
        vary = [header.strip() for header in response["Vary"].split(",")]
        vary = [header for header in vary if header and header.lower() != "cookie"]
        if vary:
            response["Vary"] = ", ".join(vary)
        else:
            del response["Vary"]


def is_admin_request(request: HttpRequest) -> bool:
    admin_path = settings.WAGTAILADMIN_PATH.lstrip("/")
    return request.path_info.lstrip("/").startswith(admin_path)


class FrontOfficeCSPMiddleware(ContentSecurityPolicyMiddleware):
    """
    Send the policies of the ``SECURE_CSP`` and ``SECURE_CSP_REPORT_ONLY`` settings, except in the
    admin: Wagtail relies on inline scripts and is not compatible with a strict policy yet, see
    https://wagtail.org/blog/towards-strict-csp-support-via-gsoc-2025/

    Placed inside IframeMiddleware, which then adds its "frame-ancestors" directive to the enforced
    policy: Django never replaces a Content-Security-Policy header already set on the response.
    """

    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        if is_admin_request(request):
            return response
        return super().process_response(request, response)


class RejectNullCharactersMiddleware:
    """
    Answer HTTP 400 to requests with a NUL character in their path or query string.

    PostgreSQL text values cannot contain NUL characters: psycopg raises a
    ``ValueError`` as soon as one reaches a query, which ends up as a 500. Django
    only rejects them in form fields, so any path segment or query parameter
    used in a lookup (``?site=`` of the pages API, page slugs, search…) would
    otherwise crash, including in Wagtail code we do not control.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if "\x00" in request.path or any(
            "\x00" in key or any("\x00" in value for value in values) for key, values in request.GET.lists()
        ):
            raise InvalidQueryParameter("Null character in URL")
        return self.get_response(request)


class IframeMiddleware:
    """
    Iframe embedding support:

    - flags requests coming from an iframe (``request.iframe``) so templates
      can render a stripped-down layout,
    - emits a ``Content-Security-Policy: frame-ancestors`` directive built
      from the per-site ``CmsDsfrConfig.iframe_allow_origins`` setting.

    ``X-Frame-Options`` is intentionally left to Django's
    ``XFrameOptionsMiddleware`` (see ``X_FRAME_OPTIONS`` in settings): it only
    acts as a legacy fallback, as browsers supporting ``frame-ancestors``
    ignore it.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request.iframe = request.headers.get("Sec-Fetch-Dest") in _FRAME_FETCH_DESTS

        response = self.get_response(request)

        self._set_frame_ancestors(request, response)
        patch_vary_headers(response, ("Sec-Fetch-Dest",))

        return response

    def _set_frame_ancestors(self, request: HttpRequest, response: HttpResponse) -> None:
        value = "'self'"

        # Never relax framing for the back office: only front-office pages
        # may be embedded by the configured external origins.
        if not is_admin_request(request):
            try:
                config = CmsDsfrConfig.for_request(request)
                origins = [line.strip() for line in config.iframe_allow_origins.splitlines() if line.strip()]
                if origins:
                    value = " ".join(["'self'", *(f"https://{origin}" for origin in origins)])
            except Exception:
                # Fail closed, but never silently: a misconfiguration here
                # would otherwise disable embedding without any trace.
                logger.warning(
                    "IframeMiddleware: could not resolve allowed iframe origins, falling back to 'self'",
                    exc_info=True,
                )

        directive = f"frame-ancestors {value}"
        # Keep a policy already set by the view (e.g. Wagtail's document serve view
        # sends "default-src 'none'" to block scripts in uploaded files)
        existing = response.headers.get("Content-Security-Policy")
        if existing and "frame-ancestors" not in existing:
            directive = f"{existing.rstrip('; ')}; {directive}"
        elif existing:
            return
        response.headers["Content-Security-Policy"] = directive
