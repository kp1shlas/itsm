"""Шифрование секретов на уровне приложения (Fernet)."""
import base64
import hashlib
import logging

from django.conf import settings

logger = logging.getLogger(__name__)

PREFIX = "enc:v1:"


def _key_bytes() -> bytes:
    raw = getattr(settings, "FIELD_ENCRYPTION_KEY", "") or ""
    if not raw:
        raise RuntimeError("FIELD_ENCRYPTION_KEY не задан. Выполните: python manage.py genkeys")
    data = raw.encode()
    try:
        decoded = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
        if len(decoded) == 32:
            return decoded
    except Exception:  # noqa: BLE001
        pass
    return hashlib.sha256(data).digest()


def _fernet():
    from cryptography.fernet import Fernet

    return Fernet(base64.urlsafe_b64encode(_key_bytes()))


def encrypt(value) -> str:
    if value is None or value == "":
        return ""
    return PREFIX + _fernet().encrypt(str(value).encode()).decode()


def decrypt(value) -> str:
    if not value:
        return ""
    if not str(value).startswith(PREFIX):
        return str(value)
    from cryptography.fernet import InvalidToken

    try:
        return _fernet().decrypt(str(value)[len(PREFIX):].encode()).decode()
    except InvalidToken:
        logger.error("Не удалось расшифровать значение (ключ изменён?)")
        return ""


def validate_key() -> None:
    """Проверяет, что ключ задан и пригоден для шифрования."""
    _key_bytes()
