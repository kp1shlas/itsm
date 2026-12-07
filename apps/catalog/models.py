import ipaddress

from django.core.exceptions import ValidationError
from django.db import models

from apps.core.utils import normalize_cidr


class Location(models.Model):
    name = models.CharField("Название", max_length=200, blank=True)
    building = models.CharField("Здание", max_length=120, blank=True)
    floor = models.CharField("Этаж", max_length=40, blank=True)
    room = models.CharField("Кабинет/помещение", max_length=120, blank=True)
    address = models.CharField("Адрес", max_length=255, blank=True)
    is_active = models.BooleanField("Активна", default=True)
    notes = models.TextField("Примечания", blank=True)

    class Meta:
        verbose_name = "Локация"
        verbose_name_plural = "Локации"
        ordering = ["building", "room", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["building", "floor", "room", "name"], name="uniq_location"
            )
        ]

    def __str__(self):
        parts = [p for p in (self.building, self.floor, self.room, self.name) if p]
        return " · ".join(parts) or "(без названия)"


class Hoster(models.Model):
    name = models.CharField("Название", max_length=200, unique=True)
    website = models.URLField("Сайт", blank=True)
    support_email = models.EmailField("E-mail поддержки", blank=True)
    support_phone = models.CharField("Телефон поддержки", max_length=64, blank=True)
    account_manager = models.CharField("Менеджер", max_length=200, blank=True)
    is_active = models.BooleanField("Активен", default=True)
    notes = models.TextField("Примечания", blank=True)

    class Meta:
        verbose_name = "Хостинг-провайдер"
        verbose_name_plural = "Хостинг-провайдеры"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField("Название", max_length=60, unique=True)
    slug = models.SlugField("Slug", max_length=80, unique=True, blank=True)

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify

            self.slug = slugify(self.name, allow_unicode=True) or self.name
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Subnet(models.Model):
    name = models.CharField("Название", max_length=200, blank=True)
    cidr = models.CharField("Сеть (CIDR)", max_length=64, unique=True)
    vlan = models.PositiveIntegerField("VLAN", null=True, blank=True)
    gateway = models.GenericIPAddressField("Шлюз", blank=True, null=True)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Подсеть"
        verbose_name_plural = "Подсети"
        ordering = ["cidr"]

    def clean(self):
        self.cidr = normalize_cidr(self.cidr)
        if self.gateway:
            net = ipaddress.ip_network(self.cidr, strict=False)
            addr = ipaddress.ip_address(self.gateway)
            if addr not in net:
                raise ValidationError({"gateway": "Шлюз должен находиться внутри указанной сети."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        label = f"{self.name} " if self.name else ""
        return f"{label}{self.cidr}".strip()
