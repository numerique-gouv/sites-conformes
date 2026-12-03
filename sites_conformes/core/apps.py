from django.apps import AppConfig
from django.core import checks


class ContentManagerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "sites_conformes.core"
    label = "sites_conformes_core"

    # Monkey patches are applied in the ready() method of the AppConfig, which is called when the app is loaded.
    # This ensures that the patches are applied before any code that relies on the patched behavior is executed.
    # To be removed once wagtail-localize fixes the bug in handle_image_block (https://github.com/wagtail/wagtail-localize/pull/935)
    def ready(self):
        from .monkey_patches import patch_wagtail_localize_handle_image_block

        patch_wagtail_localize_handle_image_block()

        # A translated home page receives the page permissions and the workflow of its site
        from wagtail.signals import copy_for_translation_done

        from .services.sites import give_translated_root_page_the_site_access

        copy_for_translation_done.connect(
            give_translated_root_page_the_site_access, dispatch_uid="give_translated_root_page_the_site_access"
        )

        # Wagtail registers every concrete page class descending from its base page model,
        # including a swapped-out ContentPage, which would keep it creatable in the admin.
        from wagtail.models import PAGE_MODEL_CLASSES

        PAGE_MODEL_CLASSES[:] = [model for model in PAGE_MODEL_CLASSES if not model._meta.swapped]

        from .multisite_isolation import (
            check_groups_without_site,
            check_multisite_isolation_middleware,
            check_multisite_isolation_setting,
        )

        checks.register(check_multisite_isolation_setting, checks.Tags.database)
        checks.register(check_groups_without_site, checks.Tags.database)
        checks.register(check_multisite_isolation_middleware)
