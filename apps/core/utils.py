"""Общие утилиты: работа с IP/CIDR, нормализация, аудит-хелперы."""
import ipaddress

from django.core.exceptions import ValidationError


def normalize_ip(value: str) -> str:
    """Нормализует IP-адрес IPv4/IPv6. Бросает ValidationError при ошибке."""
    if value is None:
        raise ValidationError("IP-адрес не указан.")
    text = str(value).strip()
    if not text:
        raise ValidationError("IP-адрес не указан.")
    try:
        return str(ipaddress.ip_address(text))
    except ValueError as exc:
        raise ValidationError(f"Некорректный IP-адрес: {text}") from exc


def normalize_cidr(value: str) -> str:
    """Нормализует сеть CIDR (host bits сбрасываются)."""
    text = str(value or "").strip()
    if not text:
        raise ValidationError("Сеть не указана.")
    try:
        return str(ipaddress.ip_network(text, strict=False))
    except ValueError as exc:
        raise ValidationError(f"Некорректная сеть: {text}") from exc


def ip_in_cidr(ip: str, cidr: str) -> bool:
    try:
        return ipaddress.ip_address(ip) in ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return False


def client_ip(request) -> str:
    """IP клиента. X-Forwarded-For учитывается только при TRUST_PROXY_HEADERS."""
    from django.conf import settings

    if getattr(settings, "TRUST_PROXY_HEADERS", False):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            first = forwarded.split(",")[0].strip()
            if first:
                return first
    return request.META.get("REMOTE_ADDR", "") or ""


def parse_ip_list(value: str) -> list[tuple[str, str]]:
    """Разбирает строку '10.0.0.5:private; 8.8.8.8:public' в список (ip, role).

    Роль необязательна -> 'private'. Для IPv6 роль отделяется двоеточием после
    закрывающей скобки либо последним ':' вне адреса — используем формат
    '<ip>|<role>' как безопасную альтернативу.
    """
    result: list[tuple[str, str]] = []
    if not value:
        return result
    for chunk in str(value).replace("\n", ";").split(";"):
        item = chunk.strip()
        if not item:
            continue
        role = "private"
        if "|" in item:
            ip_part, role_part = item.split("|", 1)
            item, role = ip_part.strip(), role_part.strip() or "private"
        elif item.count(":") == 1 and ":" in item:
            ip_part, role_part = item.split(":", 1)
            if role_part.strip() and not role_part.strip().isdigit():
                item, role = ip_part.strip(), role_part.strip()
        if not item:
            continue
        result.append((normalize_ip(item), role))
    return result


def format_ip_list(ips) -> str:
    """Обратное преобразование списка IP в строку для Excel."""
    return "; ".join(f"{ip.ip}|{ip.role}" for ip in ips)