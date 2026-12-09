from config.settings import *  # NOSONAR # noqa: F401,F403

# Enable db_storage for testing its functionality
SF_USE_DB_STORAGE = True
if "sites_conformes.db_storage" not in INSTALLED_APPS:  # noqa: F405
    INSTALLED_APPS.insert(-1, "sites_conformes.db_storage")  # noqa: F405

# Wagtail caches the renditions by image id, and the cache outlives each test, unlike the database.
# loaddata resets the sequences to the highest id of the fixtures, and the rollback of a test doesn't
# undo it: the ids of the next images are reused, and their renditions would come from the cache.
CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
    "renditions": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"},
}

WHITENOISE_AUTOREFRESH = True
WHITENOISE_MANIFEST_STRICT = False

FORCE_SCRIPT_NAME = ""
WAGTAILADMIN_BASE_URL = "http://localhost"
WAGTAIL_2FA_REQUIRED = False
