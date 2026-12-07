"""Запись событий безопасности в неизменяемый журнал."""
import logging

logger = logging.getLogger(__name__)


def log_event(
    action,
    request=None,
    actor=None,
    target=None,
    target_model="",
    target_pk=None,
    details=None,
    ip=None,
    user_agent=None,
):
    from apps.auditlog.models import AuditLog
    from apps.core.current_user import get_current_user
    from apps.core.utils import client_ip

    if actor is None:
        actor = get_current_user()
        if actor is not None and not getattr(actor, "is_authenticated", False):
            actor = None

    if ip is None and request is not None:
        ip = client_ip(request)
        if ip and not _valid_ip(ip):
            ip = None
    if user_agent is None and request is not None:
        user_agent = request.META.get("HTTP_USER_AGENT", "")

    actor_label = ""
    if actor is not None:
        actor_label = getattr(actor, "get_full_name", lambda: "")() or getattr(actor, "username", "")

    try:
        return AuditLog.objects.create(
            action=action,
            actor=actor if getattr(actor, "pk", None) else None,
            actor_label=actor_label,
            target_model=target_model,
            target_pk=str(target_pk or (getattr(target, "pk", "") or "")),
            target_repr=str(target)[:300] if target is not None else "",
            ip=ip or None,
            user_agent=(user_agent or "")[:300],
            details=details or {},
        )
    except Exception:  # pragma: no cover - журнал не должен ломать основной поток
        logger.exception("Не удалось записать событие журнала: %s", action)
        return None


def _valid_ip(value: str) -> bool:
    import ipaddress

    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False