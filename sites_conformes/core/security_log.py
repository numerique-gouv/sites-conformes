"""
Write security events to the `sites_conformes.security` logger: logins, logouts, failed logins and
changes made in the admin outside of the pages (users, groups, settings, snippets...).

Accounts are identified by their primary key only. The username typed in a failed login is never
logged, as it may be a password typed in the wrong field.

The receivers are connected from `ContentManagerConfig.ready()`.
"""

import logging

from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db.models.signals import post_save
from django.dispatch import receiver
from wagtail.models import ModelLogEntry

logger = logging.getLogger("sites_conformes.security")

# X-Forwarded-For is sent by the client and completed by the proxies, so its length is not bounded
MAX_HEADER_LENGTH = 200


def describe_client(request) -> str:
    if request is None:
        return "ip=None forwarded_for=None"

    forwarded_for = request.headers.get("X-Forwarded-For", "")[:MAX_HEADER_LENGTH]
    # %r escapes the line breaks, which could otherwise be used to forge log entries
    return "ip=%s forwarded_for=%r" % (request.META.get("REMOTE_ADDR"), forwarded_for)


@receiver(user_logged_in, dispatch_uid="sites_conformes_log_login")
def log_login(sender, request, user, **kwargs):
    logger.info("event=login user=%s %s", user.pk, describe_client(request))


@receiver(user_logged_out, dispatch_uid="sites_conformes_log_logout")
def log_logout(sender, request, user, **kwargs):
    if user is not None:
        logger.info("event=logout user=%s %s", user.pk, describe_client(request))


@receiver(user_login_failed, dispatch_uid="sites_conformes_log_login_failure")
def log_login_failure(sender, credentials, request=None, **kwargs):
    User = get_user_model()
    username = credentials.get(User.USERNAME_FIELD) or credentials.get("username")
    user_id = None
    # PostgreSQL refuses null characters
    if username and "\x00" not in username:
        user_id = User.objects.filter(**{User.USERNAME_FIELD: username}).values_list("pk", flat=True).first()

    logger.warning("event=login_failed user=%s %s", user_id or "unknown", describe_client(request))


@receiver(post_save, sender=ModelLogEntry, dispatch_uid="sites_conformes_log_admin_action")
def log_admin_action(sender, instance, created, **kwargs):
    if created:
        content_type = instance.content_type
        logger.info(
            "event=admin_action action=%s model=%s object=%r user=%s",
            instance.action,
            f"{content_type.app_label}.{content_type.model}" if content_type else None,
            instance.object_id,
            instance.user_id,
        )
