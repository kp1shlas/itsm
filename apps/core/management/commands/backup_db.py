"""Резервная копия SQLite-базы (VACUUM INTO) с ротацией."""
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Создаёт резервную копию SQLite-базы в backups/ и удаляет старые копии"

    def add_arguments(self, parser):
        parser.add_argument("--keep", type=int, default=30, help="Сколько последних копий хранить")

    def handle(self, *args, **options):
        db_name = settings.DATABASES["default"].get("NAME")
        if not db_name or not str(db_name).endswith((".sqlite3", ".db")):
            self.stderr.write("Резервирование поддерживается только для SQLite.")
            return

        backups_dir = Path(settings.BASE_DIR) / "backups"
        backups_dir.mkdir(parents=True, exist_ok=True)
        target = backups_dir / f"itam-{datetime.now():%Y%m%d-%H%M%S}.sqlite3"

        with connection.cursor() as cursor:
            cursor.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            safe_path = str(target).replace("'", "''")
            cursor.execute(f"VACUUM INTO '{safe_path}';")

        self.stdout.write(self.style.SUCCESS(f"Копия создана: {target}"))

        copies = sorted(backups_dir.glob("itam-*.sqlite3"), key=lambda p: p.stat().st_mtime, reverse=True)
        keep = max(1, options["keep"])
        for old in copies[keep:]:
            old.unlink(missing_ok=True)
            self.stdout.write(f"Удалена старая копия: {old.name}")

        self.stdout.write(
            self.style.WARNING(
                "Не забудьте отдельно сохранить FIELD_ENCRYPTION_KEY из .env: "
                "без него резервная копия не позволит расшифровать пароли."
            )
        )