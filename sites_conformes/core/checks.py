from django.conf import settings
from django.core import checks


@checks.register(checks.Tags.compatibility)
def check_public_renditions_domain(app_configs, **kwargs):
    """The renditions custom domain gets its scheme from `url_protocol`, so it must not carry one itself."""
    domain = settings.STORAGES.get("renditions", {}).get("OPTIONS", {}).get("custom_domain") or ""
    if domain.lower().startswith(("http://", "https://")):
        return [
            checks.Error(
                "S3_PUBLIC_RENDITIONS_DOMAIN must be a domain name, not a URL.",
                hint="Remove the http:// or https:// prefix, e.g. S3_PUBLIC_RENDITIONS_DOMAIN=medias.example.gouv.fr.",
                id="sites_conformes_core.E002",
            )
        ]
    return []
