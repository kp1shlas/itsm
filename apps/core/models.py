from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.utils import normalize_cidr


class AllowedNetwork(models.Model):
    """Сеть (CIDR), с которой разрешён доступ к системе."""

    cidr = models.CharField("Сеть (CIDR)", max_length=64, unique=True)
    description = models.CharField("Описание", max_length=255, blank=True)
    is_active = models.BooleanField("Активна", default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Кем создана",
    )
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    class Meta:
        verbose_name = "Разрешённая сеть"
        verbose_name_plural = "Разрешённые сети"
        ordering = ["cidr"]

    def clean(self):
        self.cidr = normalize_cidr(self.cidr)

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.cidr


class SavedFilter(models.Model):
    """Сохранённый набор фильтров списка для пользователя."""

    SECTION_CHOICES = [
        ("equipment", "Оборудование"),
        ("servers", "Серверы"),
        ("vms", "Виртуальные машины"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Пользователь")
    section = models.CharField("Раздел", max_length=20, choices=SECTION_CHOICES)
    name = models.CharField("Название", max_length=80)
    querystring = models.CharField("Строка фильтра", max_length=2000, blank=True)
    is_default = models.BooleanField("По умолчанию", default=False)

    class Meta:
        verbose_name = "Сохранённый фильтр"
        verbose_name_plural = "Сохранённые фильтры"
        ordering = ["section", "name"]
        constraints = [
            models.UniqueConstraint(fields=["user", "section", "name"], name="uniq_savedfilter_user_section_name")
        ]

    def __str__(self):
        return f"{self.get_section_display()}: {self.name}"
