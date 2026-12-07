from config.settings import *  # NOSONAR # noqa: F401,F403

# Enable db_storage for testing its functionality
SF_USE_DB_STORAGE = True
if "sites_conformes.db_storage" not in INSTALLED_APPS:  # noqa: F405
    INSTALLED_APPS.insert(-1, "sites_conformes.db_storage")  # noqa: F405

WHITENOISE_AUTOREFRESH = True
WHITENOISE_MANIFEST_STRICT = False

FORCE_SCRIPT_NAME = ""
WAGTAILADMIN_BASE_URL = "http://localhost"
WAGTAIL_2FA_REQUIRED = False

# The test client's login() doesn't pass the request to authenticate(), which django-axes requires.
# Tests that exercise Axes enable it with override_settings.
AXES_ENABLED = False
