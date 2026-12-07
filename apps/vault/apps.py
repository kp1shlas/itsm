from django.apps import AppConfig


class VaultConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.vault"
    verbose_name = "Учётные данные"

    def ready(self):
        from . import crypto  # noqa: F401  — проверка ключа при загрузке
