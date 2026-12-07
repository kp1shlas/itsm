"""Сигналы: входы/выходы, изменения прав, удаления объектов."""
import logging

from django.contrib.auth import signals as auth_signals
from django.db.models.signals import post_delete, post_save

from apps.auditlog.services import log_event

logger = logging.getLogger(__name__)

def _on_login(sender, request, user, **kwargs):
    log_event("login_success", request=request, actor=user, details={"username": user.get_username()})

def _on_logout(sender, request, user, **kwargs):
    if user is not None:
        log_event("logout", request=request, actor=user, details={"username": user.get_username()})

def _on_login_failed(sender, credentials, request, **kwargs):
    username = (credentials or {}).get("username", "")
    log_event("login_failed", request=request, details={"username": username})

def _on_object_perm_saved(sender, instance, created, **kwargs):
    action = "permission_granted" if created else "permission_revoked"
    permission = getattr(instance, "permission", None)
    codename = getattr(permission, "codename", "")
    user = getattr(instance, "user", None)
    group = getattr(instance, "group", None)
    log_event(
        action,
        target_model=sender._meta.label_lower,
        target_pk=instance.pk,
        details={
            "permission": codename,
            "user": getattr(user, "username", "") if user else "",
            "group": getattr(group, "name", "") if group else "",
        },
    )

def _on_object_perm_deleted(sender, instance, **kwargs):
    _on_object_perm_saved(sender, instance, created=False)

def _register_delete_audit(sender_cls):
    def handler(sender, instance, **kwargs):
        log_event(
            "delete",
            target_model=sender._meta.label_lower,
            target_pk=instance.pk,
        )
    post_delete.connect(handler, sender=sender_cls, weak=False)

def register():
    auth_signals.user_logged_in.connect(_on_login, weak=False)
    auth_signals.user_logged_out.connect(_on_logout, weak=False)
    auth_signals.user_login_failed.connect(_on_login_failed, weak=False)

    try:
        from guardian.models import GroupObjectPermission, UserObjectPermission

        post_save.connect(_on_object_perm_saved, sender=UserObjectPermission, weak=False)
        post_delete.connect(_on_object_perm_deleted, sender=UserObjectPermission, weak=False)
        post_save.connect(_on_object_perm_saved, sender=GroupObjectPermission, weak=False)
        post_delete.connect(_on_object_perm_deleted, sender=GroupObjectPermission, weak=False)
    except Exception:  # pragma: no cover
        logger.exception("Не удалось подключить аудит объектных прав")

    try:
        from apps.inventory.models import Equipment
        from apps.infrastructure.models import Server, VirtualMachine
        from apps.vault.models import Credential

        for model in (Equipment, Server, VirtualMachine, Credential):
            _register_delete_audit(model)
    except Exception:  # pragma: no cover
        logger.exception("Не удалось подключить аудит удаления")

register()