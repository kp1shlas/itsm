"""Middleware: текущий пользователь, IP-allowlist."""
import logging

from django.conf import settings
from django.http import HttpResponseForbidden
from django.template.loader import render_to_string

from apps.core import current_user
from apps.core.utils import client_ip, ip_in_cidr

logger = logging.getLogger(__name__)

EXEMPT_PREFIXES = ("/healthz", "/static/", "/favicon.ico")


class CurrentUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        current_user.set_current_user(getattr(request, "user", None))
        try:
            return self.get_response(request)
        finally:
            current_user.set_current_user(None)


class IPAllowlistMiddleware:
    """Разрешает доступ только с IP из активных AllowedNetwork (fail-closed)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        if any(path.startswith(prefix) for prefix in EXEMPT_PREFIXES):
            return self.get_response(request)
        if request.path_info.startswith(settings.STATIC_URL):
            return self.get_response(request)

        ip = client_ip(request)
        if self._is_allowed(ip):
            return self.get_response(request)

        self._audit_denied(request, ip)
        html = render_to_string("core/ip_denied.html", {"client_ip": ip}, request=request)
        return HttpResponseForbidden(html)

    @staticmethod
    def _is_allowed(ip: str) -> bool:
        from apps.core.models import AllowedNetwork

        if not ip:
            return False
        networks = list(AllowedNetwork.objects.filter(is_active=True).values_list("cidr", flat=True))
        if not networks:
            # fail-closed, но локальные подключения на самом сервере не блокируем
            return ip in {"127.0.0.1", "::1"}
        return any(ip_in_cidr(ip, cidr) for cidr in networks)

    @staticmethod
    def _audit_denied(request, ip: str) -> None:
        try:
            from apps.auditlog.services import log_event

            log_event(
                action="ip_denied",
                request=request,
                actor=None,
                ip=ip,
                details={"path": request.path_info, "method": request.method},
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:300],
            )
        except Exception:  # pragma: no cover - аудит не должен ломать отказ
            logger.exception("Не удалось записать отказ доступа по IP")
        logger.warning("Отказ доступа по IP: %s на %s", ip, request.path_info)