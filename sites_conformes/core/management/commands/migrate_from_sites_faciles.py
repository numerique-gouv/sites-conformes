"""
Deprecated alias of the migrate_to_packaged_version command.

Kept for backward compatibility with deployments that still call the old name.
Use instead:
    python manage.py migrate_to_packaged_version --no-input
"""

import warnings

from .migrate_to_packaged_version import Command as MigrateToPackagedVersionCommand

DEPRECATION_MESSAGE = "The migrate_from_sites_faciles command is deprecated, use migrate_to_packaged_version instead."


class Command(MigrateToPackagedVersionCommand):
    help = "Deprecated: use migrate_to_packaged_version instead."

    def handle(self, *args, **options):
        warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
        # DeprecationWarning is hidden by default: also show it in the deployment logs
        self.stderr.write(self.style.WARNING(DEPRECATION_MESSAGE))
        return super().handle(*args, **options)
