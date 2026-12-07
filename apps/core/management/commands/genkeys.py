"""Генерация SECRET_KEY и FIELD_ENCRYPTION_KEY в .env."""
from pathlib import Path

from cryptography.fernet import Fernet
from django.core.management.base import BaseCommand
from django.core.management.utils import get_random_secret_key

from config.settings import BASE_DIR


class Command(BaseCommand):
    help = "Создаёт SECRET_KEY и FIELD_ENCRYPTION_KEY в файле .env"

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Перезаписать существующие ключи (ОПАСНО)")

    def handle(self, *args, **options):
        env_path = Path(BASE_DIR) / ".env"
        existing = {}
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    key, value = line.split("=", 1)
                    existing[key.strip()] = value.strip()

        secret = existing.get("SECRET_KEY", "")
        field_key = existing.get("FIELD_ENCRYPTION_KEY", "")

        if options["force"] or not secret:
            secret = get_random_secret_key()
        if options["force"] or not field_key:
            field_key = Fernet.generate_key().decode()

        existing["SECRET_KEY"] = secret
        existing["FIELD_ENCRYPTION_KEY"] = field_key
        existing.setdefault("DEBUG", "false")
        existing.setdefault("ALLOWED_HOSTS", "localhost,127.0.0.1")
        existing.setdefault("CSRF_TRUSTED_ORIGINS", "http://localhost:8787")
        existing.setdefault("APP_PORT", "8787")
        existing.setdefault("TRUST_PROXY_HEADERS", "false")

        lines = [f"{key}={value}" for key, value in existing.items()]
        env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        self.stdout.write(self.style.SUCCESS(f"Ключи записаны в {env_path}"))
        self.stdout.write(
            self.style.WARNING(
                "Обязательно сохраните копию FIELD_ENCRYPTION_KEY отдельно от базы данных: "
                "без него пароли восстановить невозможно."
            )
        )