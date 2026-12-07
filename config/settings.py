"""Настройки Django для ITAM."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on", "y", "да"}


def env_list(name: str, default: str = "") -> list[str]:
    value = os.getenv(name, default)
    return [item.strip() for item in value.split(",") if item.strip()]


SECRET_KEY = os.getenv("SECRET_KEY", "")
FIELD_ENCRYPTION_KEY = os.getenv("FIELD_ENCRYPTION_KEY", "")

DEBUG = env_bool("DEBUG", True)
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "http://localhost:8787")
APP_PORT = int(os.getenv("APP_PORT", "8787"))
TRUST_PROXY_HEADERS = env_bool("TRUST_PROXY_HEADERS", False)

if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-secret-key-do-not-use-in-production"
    else:
        raise RuntimeError("SECRET_KEY не задан. Выполните: python manage.py genkeys")

if not FIELD_ENCRYPTION_KEY:
    if DEBUG:
        # Небезопасная заглушка только для разработки; секреты перестанут
        # расшифровываться после замены ключа.
        FIELD_ENCRYPTION_KEY = "dev-only-insecure-field-key-00000000000000000000000000"
    else:
        raise RuntimeError("FIELD_ENCRYPTION_KEY не задан. Выполните: python manage.py genkeys")

INSTALLED_APPS = [
    "unfold",  # до django.contrib.admin
    "unfold.contrib.filters",
    "unfold.contrib.forms",
    "unfold.contrib.inlines",
    "unfold.contrib.import_export",
    "unfold.contrib.guardian",
    "unfold.contrib.simple_history",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "whitenoise.runserver_nostatic",
    "simple_history",
    "guardian",
    "import_export",
    # локальные приложения
    "apps.core",
    "apps.accounts",
    "apps.catalog",
    "apps.inventory",
    "apps.infrastructure",
    "apps.vault",
    "apps.auditlog",
    "apps.exchange",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.core.middleware.CurrentUserMiddleware",
    "apps.core.middleware.IPAllowlistMiddleware",
    "apps.accounts.middleware.MustChangePasswordMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "data" / "db.sqlite3",
    }
}

(BASE_DIR / "data").mkdir(parents=True, exist_ok=True)

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = os.getenv("TIME_ZONE", "Europe/Moscow")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "guardian.backends.ObjectPermissionBackend",
]
ANONYMOUS_USER_NAME = None

LOGIN_URL = "admin:login"
LOGIN_REDIRECT_URL = "admin:index"
LOGOUT_REDIRECT_URL = "admin:login"

SESSION_COOKIE_AGE = 60 * 30
SESSION_SAVE_EVERY_REQUEST = True
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "SAMEORIGIN"

DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024

LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "file": {
            "level": "INFO",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": LOG_DIR / "itam.log",
            "maxBytes": 10 * 1024 * 1024,
            "backupCount": 5,
            "formatter": "verbose",
            "encoding": "utf-8",
        },
        "console": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["file", "console"],
        "level": "INFO",
    },
}

# ---------------------------------------------------------------------------
# django-unfold (тема админки)
# ---------------------------------------------------------------------------
UNFOLD = {
    "SITE_TITLE": "ITAM",
    "SITE_HEADER": "Учёт ИТ-активов",
    "SITE_SUBHEADER": "Оборудование · Серверы · Учётные данные",
    "SITE_URL": "/",
    "SITE_SYMBOL": "dns",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "DASHBOARD_CALLBACK": "apps.core.dashboard.dashboard_callback",
    "STYLES": ["css/admin.css"],
    "COLORS": {
        "primary": {
            "50": "238 242 255",
            "100": "224 231 255",
            "200": "199 210 254",
            "300": "165 180 252",
            "400": "129 140 248",
            "500": "99 102 241",
            "600": "79 70 229",
            "700": "67 56 202",
            "800": "55 48 163",
            "900": "49 46 129",
            "950": "30 27 75",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "Оборудование",
                "icon": "devices",
                "items": [
                    {"title": "Оборудование", "icon": "inventory_2", "link": "/admin/inventory/equipment/"},
                    {"title": "Добавить", "icon": "add", "link": "/admin/inventory/equipment/add/"},
                ],
            },
            {
                "title": "Серверы",
                "icon": "dns",
                "items": [
                    {"title": "Серверы", "icon": "dns", "link": "/admin/infrastructure/server/"},
                    {"title": "Виртуальные машины", "icon": "memory", "link": "/admin/infrastructure/virtualmachine/"},
                    {"title": "IP-адреса", "icon": "lan", "link": "/admin/infrastructure/ipaddress/"},
                    {"title": "Добавить сервер", "icon": "add", "link": "/admin/infrastructure/server/add/"},
                ],
            },
            {
                "title": "Учётные данные",
                "icon": "key",
                "items": [
                    {"title": "Учётные данные", "icon": "key", "link": "/admin/vault/credential/"},
                    {"title": "Группы", "icon": "folder", "link": "/admin/vault/credentialgroup/"},
                    {"title": "Добавить", "icon": "add", "link": "/admin/vault/credential/add/"},
                ],
            },
            {
                "title": "Справочники",
                "icon": "list",
                "items": [
                    {"title": "Сотрудники", "icon": "badge", "link": "/admin/accounts/person/"},
                    {"title": "Подразделения", "icon": "groups", "link": "/admin/accounts/department/"},
                    {"title": "Локации", "icon": "location_on", "link": "/admin/catalog/location/"},
                    {"title": "Хостинги", "icon": "cloud", "link": "/admin/catalog/hoster/"},
                    {"title": "Подсети", "icon": "lan", "link": "/admin/catalog/subnet/"},
                    {"title": "Теги", "icon": "tag", "link": "/admin/catalog/tag/"},
                ],
            },
            {
                "title": "Безопасность",
                "icon": "shield",
                "items": [
                    {"title": "Пользователи", "icon": "person", "link": "/admin/accounts/user/"},
                    {"title": "Группы (роли)", "icon": "groups", "link": "/admin/auth/group/"},
                    {"title": "IP-доступ", "icon": "vpn_lock", "link": "/admin/core/allowednetwork/"},
                    {"title": "Журнал", "icon": "history", "link": "/admin/auditlog/auditlog/"},
                ],
            },
        ],
    },
}
