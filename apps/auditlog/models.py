from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class AuditLog(models.Model):
    ACTIONS = [
        ("login_success", "Вход"),
        ("login_failed", "Неудачный вход"),
        ("logout", "Выход"),
        ("reveal_secret", "Показ секрета"),
        ("copy_secret", "Копирование секрета"),
        ("reveal_denied", "Отказ в показе секрета"),
        ("credential_changed", "Изменён секрет"),
        ("permission_granted", "Выдан доступ"),
        ("permission_revoked", "Отозван доступ"),
        ("ip_denied", "Отказ по IP"),
        ("import", "Импорт"),
        ("export", "Экспорт"),
        ("bulk_create", "Массовое создание"),
        ("bulk_update", "Массовое изменение"),
        ("clone", "Клонирование"),
        ("delete", "Удаление"),
        ("user_created", "Создан пользователь"),
        ("user_disabled", "Отключён пользователь"),
        ("password_reset", "Сброс пароля"),
        ("allowlist_changed", "Изменён IP-доступ"),
    ]

    created_at = models.DateTimeField("Время", auto_now_add=True, db_index=True)
    action = models.CharField("Действие", max_length=40, choices=ACTIONS, db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_events",
        verbose_name="Пользователь",
    )
    actor_label = models.CharField("Пользователь (текст)", max_length=255, blank=True)
    target_model = models.CharField("Модель", max_length=120, blank=True)
    target_pk = models.CharField("ID объекта", max_length=64, blank=True)
    target_repr = models.CharField("Объект", max_length=300, blank=True)
    ip = models.GenericIPAddressField("IP", null=True, blank=True)
    user_agent = models.CharField("User-Agent", max_length=300, blank=True)
    details = models.JSONField("Детали", default=dict, blank=True)

    class Meta:
        verbose_name = "Событие журнала"
        verbose_name_plural = "Журнал безопасности"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValidationError("Журнал безопасности неизменяем.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Записи журнала безопасности нельзя удалять.")

    def __str__(self):
        return f"{self.created_at:%d.%m.%Y %H:%M:%S} {self.get_action_display()}"
