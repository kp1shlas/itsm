from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from simple_history.models import HistoricalRecords


class Equipment(models.Model):
    KIND_CHOICES = [
        ("laptop", "Ноутбук"),
        ("desktop", "ПК"),
        ("monoblock", "Моноблок"),
        ("monitor", "Монитор"),
        ("printer", "Принтер/МФУ"),
        ("network", "Сетевое оборудование"),
        ("phone", "Телефон"),
        ("other", "Другое"),
    ]
    STATUS_CHOICES = [
        ("in_use", "В эксплуатации"),
        ("storage", "На складе"),
        ("repair", "В ремонте"),
        ("decommissioned", "Списано"),
        ("lost", "Утеряно"),
    ]

    kind = models.CharField("Тип", max_length=20, choices=KIND_CHOICES, default="other")
    name = models.CharField("Название", max_length=200, blank=True, null=True)
    brand = models.CharField("Производитель", max_length=120, blank=True, null=True)
    model = models.CharField("Модель", max_length=120, blank=True, null=True)
    serial_number = models.CharField("Серийный номер", max_length=120, blank=True, unique=True, null=True)
    inventory_number = models.CharField("Инвентарный номер", max_length=120, blank=True, unique=True, null=True)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default="in_use")
    location = models.ForeignKey(
        "catalog.Location",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="equipment",
        verbose_name="Где находится",
    )
    assigned_to = models.ForeignKey(
        "accounts.Person",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="equipment",
        verbose_name="На ком записано",
    )
    department = models.ForeignKey(
        "accounts.Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="equipment",
        verbose_name="Подразделение",
    )
    purchase_date = models.DateField("Дата покупки", null=True, blank=True)
    warranty_until = models.DateField("Гарантия до", null=True, blank=True)
    supplier = models.CharField("Поставщик", max_length=200, blank=True, null=True)
    cost = models.DecimalField("Стоимость", max_digits=12, decimal_places=2, null=True, blank=True)
    network_name = models.CharField("Сетевое имя", max_length=120, blank=True, null=True)
    tags = models.ManyToManyField("catalog.Tag", blank=True, related_name="equipment", verbose_name="Теги")
    notes = models.TextField("Примечания", blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Кем создано",
    )
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Оборудование"
        verbose_name_plural = "Оборудование"
        ordering = ["kind", "name"]

    def clean(self):
        if not self.serial_number and not self.inventory_number and not self.name:
            raise ValidationError("Укажите серийный номер, инвентарный номер или хотя бы название.")
        if self.purchase_date and self.warranty_until and self.warranty_until < self.purchase_date:
            raise ValidationError({"warranty_until": "Дата окончания гарантии раньше даты покупки."})

    def __str__(self):
        return self.name or self.serial_number or self.inventory_number or f"Оборудование #{self.pk}"
