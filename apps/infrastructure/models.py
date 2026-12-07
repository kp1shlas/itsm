import ipaddress

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from simple_history.models import HistoricalRecords

from apps.core.utils import normalize_ip


class Server(models.Model):
    STATUS_CHOICES = [
        ("active", "Активен"),
        ("maintenance", "Обслуживание"),
        ("off", "Выключен"),
        ("reserve", "Резерв"),
    ]
    PURPOSE_CHOICES = [
        ("prod", "Production"),
        ("stage", "Staging"),
        ("dev", "Development"),
        ("backup", "Backup"),
        ("other", "Другое"),
    ]
    HYPERVISOR_CHOICES = [
        ("none", "Нет (bare metal)"),
        ("vmware", "VMware"),
        ("hyperv", "Hyper-V"),
        ("proxmox", "Proxmox"),
        ("kvm", "KVM"),
        ("other", "Другое"),
    ]

    name = models.CharField("Имя", max_length=200, unique=True)
    hostname = models.CharField("Hostname", max_length=200, unique=True, blank=True, null=True)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default="active")
    purpose = models.CharField("Назначение", max_length=20, choices=PURPOSE_CHOICES, default="prod")
    os = models.CharField("ОС", max_length=200, blank=True, null=True)
    cpu_cores = models.PositiveIntegerField("CPU (ядра)", null=True, blank=True)
    ram_gb = models.PositiveIntegerField("RAM (ГБ)", null=True, blank=True)
    disk_gb = models.PositiveIntegerField("Диск (ГБ)", null=True, blank=True)
    hypervisor = models.CharField("Гипервизор", max_length=20, choices=HYPERVISOR_CHOICES, default="none")
    hoster = models.ForeignKey(
        "catalog.Hoster",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="servers",
        verbose_name="Хостинг",
    )
    location = models.ForeignKey(
        "catalog.Location",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="servers",
        verbose_name="Расположение (ЦОД)",
    )
    responsible = models.ForeignKey(
        "accounts.Person",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="servers",
        verbose_name="Ответственный",
    )
    rent_until = models.DateField("Аренда до", null=True, blank=True)
    monthly_cost = models.DecimalField("Стоимость/мес", max_digits=12, decimal_places=2, null=True, blank=True)
    tags = models.ManyToManyField("catalog.Tag", blank=True, related_name="servers", verbose_name="Теги")
    notes = models.TextField("Примечания", blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Кем создан",
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Сервер"
        verbose_name_plural = "Серверы"
        ordering = ["name"]

    def __str__(self):
        return self.name


class IPAddress(models.Model):
    ROLE_CHOICES = [
        ("public", "Публичный"),
        ("private", "Приватный"),
        ("management", "Management"),
        ("vip", "VIP"),
        ("service", "Сервисный"),
    ]

    ip = models.GenericIPAddressField("IP-адрес", unique=True)
    role = models.CharField("Роль", max_length=20, choices=ROLE_CHOICES, default="private")
    subnet = models.ForeignKey(
        "catalog.Subnet",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ip_addresses",
        verbose_name="Подсеть",
    )
    server = models.ForeignKey(
        Server,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="ip_addresses",
        verbose_name="Сервер",
    )
    vm = models.ForeignKey(
        "VirtualMachine",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="ip_addresses",
        verbose_name="Виртуальная машина",
    )
    note = models.CharField("Примечание", max_length=255, blank=True)

    class Meta:
        verbose_name = "IP-адрес"
        verbose_name_plural = "IP-адреса"
        ordering = ["ip"]

    def clean(self):
        self.ip = normalize_ip(self.ip)
        owners = [bool(self.server_id), bool(self.vm_id)]
        if sum(owners) != 1:
            raise ValidationError("Укажите ровно одного владельца: сервер ИЛИ виртуальную машину.")
        if self.subnet:
            net = ipaddress.ip_network(self.subnet.cidr, strict=False)
            if ipaddress.ip_address(self.ip) not in net:
                raise ValidationError({"subnet": "IP-адрес не входит в выбранную подсеть."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.ip


class VirtualMachine(models.Model):
    STATUS_CHOICES = [
        ("running", "Запущена"),
        ("stopped", "Остановлена"),
        ("suspended", "Приостановлена"),
        ("decommissioned", "Выведена"),
    ]
    PURPOSE_CHOICES = Server.PURPOSE_CHOICES

    name = models.CharField("Имя", max_length=200)
    host_server = models.ForeignKey(
        Server,
        on_delete=models.CASCADE,
        related_name="virtual_machines",
        verbose_name="Хост-сервер",
    )
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default="running")
    purpose = models.CharField("Назначение", max_length=20, choices=PURPOSE_CHOICES, default="prod")
    os = models.CharField("ОС", max_length=200, blank=True, null=True)
    cpu_cores = models.PositiveIntegerField("CPU (ядра)", null=True, blank=True)
    ram_gb = models.PositiveIntegerField("RAM (ГБ)", null=True, blank=True)
    disk_gb = models.PositiveIntegerField("Диск (ГБ)", null=True, blank=True)
    responsible = models.ForeignKey(
        "accounts.Person",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="vms",
        verbose_name="Ответственный",
    )
    tags = models.ManyToManyField("catalog.Tag", blank=True, related_name="vms", verbose_name="Теги")
    notes = models.TextField("Примечания", blank=True, null=True)
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлена", auto_now=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Виртуальная машина"
        verbose_name_plural = "Виртуальные машины"
        ordering = ["host_server__name", "name"]
        constraints = [
            models.UniqueConstraint(fields=["host_server", "name"], name="uniq_vm_host_name")
        ]

    def __str__(self):
        return f"{self.name} ({self.host_server.name})"
