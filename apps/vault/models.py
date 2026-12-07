from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from apps.vault import crypto


class CredentialGroup(models.Model):
    name = models.CharField("Название", max_length=200, unique=True)
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
        verbose_name="Родительская группа",
    )
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Группа учётных данных"
        verbose_name_plural = "Группы учётных данных"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Credential(models.Model):
    SECRET_TYPE_CHOICES = [
        ("password", "Пароль"),
        ("ssh_key", "SSH-ключ"),
        ("api_token", "API-токен"),
        ("certificate", "Сертификат"),
        ("other", "Другое"),
    ]
    STATUS_CHOICES = [
        ("active", "Активна"),
        ("rotating", "На ротации"),
        ("disabled", "Отключена"),
    ]

    title = models.CharField("Название", max_length=200)
    login = models.CharField("Логин", max_length=200, blank=True)
    secret_encrypted = models.TextField("Секрет (зашифрован)", blank=True, editable=False)
    recovery_note_encrypted = models.TextField("Код восстановления (зашифрован)", blank=True, editable=False)
    secret_type = models.CharField("Тип секрета", max_length=20, choices=SECRET_TYPE_CHOICES, default="password")
    url = models.URLField("URL/сервис", blank=True)
    service = models.CharField("Сервис", max_length=200, blank=True)
    group = models.ForeignKey(
        CredentialGroup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="credentials",
        verbose_name="Группа",
    )
    owner = models.ForeignKey(
        "accounts.Person",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="credentials",
        verbose_name="Владелец",
    )
    department = models.ForeignKey(
        "accounts.Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="credentials",
        verbose_name="Подразделение",
    )
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default="active")
    password_changed_at = models.DateField("Секрет изменён", null=True, blank=True)
    rotation_days = models.PositiveIntegerField(
        "Ротация (дней)", default=0, help_text="0 — без ротации",
    )
    notes = models.TextField("Примечания", blank=True, help_text="Не храните здесь пароли — только описание.")
    equipment = models.ManyToManyField("inventory.Equipment", blank=True, related_name="credentials", verbose_name="Оборудование")
    servers = models.ManyToManyField("infrastructure.Server", blank=True, related_name="credentials", verbose_name="Серверы")
    vms = models.ManyToManyField("infrastructure.VirtualMachine", blank=True, related_name="credentials", verbose_name="Виртуальные машины")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Кем создана",
    )
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлена", auto_now=True)
    history = HistoricalRecords(excluded_fields=["secret_encrypted", "recovery_note_encrypted"])

    class Meta:
        verbose_name = "Учётная запись"
        verbose_name_plural = "Учётные данные"
        ordering = ["title"]
        permissions = [
            ("reveal_credential", "Может показывать и копировать секреты"),
        ]

    # -- секреты -----------------------------------------------------------
    def set_secret(self, value):
        self.secret_encrypted = crypto.encrypt(value)
        if value:
            self.password_changed_at = timezone.localdate()

    def get_secret(self) -> str:
        return crypto.decrypt(self.secret_encrypted)

    def has_secret(self) -> bool:
        return bool(self.secret_encrypted)

    def set_recovery_note(self, value):
        self.recovery_note_encrypted = crypto.encrypt(value)

    def get_recovery_note(self) -> str:
        return crypto.decrypt(self.recovery_note_encrypted)

    def has_recovery_note(self) -> bool:
        return bool(self.recovery_note_encrypted)

    @property
    def rotation_overdue(self) -> bool:
        if not self.rotation_days or not self.password_changed_at:
            return False
        return (timezone.localdate() - self.password_changed_at).days >= self.rotation_days

    def __str__(self):
        return self.title
