"""Конфигурация Excel-шаблонов для разделов."""
from apps.infrastructure.models import Server, VirtualMachine
from apps.inventory.models import Equipment

EQUIPMENT_COLUMNS = [
    "Тип",
    "Название",
    "Производитель",
    "Модель",
    "Серийный номер",
    "Инвентарный номер",
    "Статус",
    "Локация",
    "На ком записано",
    "Подразделение",
    "Дата покупки",
    "Гарантия до",
    "Поставщик",
    "Стоимость",
    "Сетевое имя",
    "Теги",
    "Примечания",
]
EQUIPMENT_EXAMPLE = [
    "Ноутбук",
    "Рабочий ноутбук бухгалтерии",
    "Lenovo",
    "ThinkPad T14",
    "SN1234567",
    "INV-0001",
    "В эксплуатации",
    "Офис · 2 · 210",
    "Иванов Иван Иванович",
    "Бухгалтерия",
    "2025-03-01",
    "2028-03-01",
    "ООО Поставщик",
    "85000",
    "PC-ACC-01",
    "бухгалтерия, важное",
    "",
]
EQUIPMENT_LISTS = {
    "Тип": [label for _, label in Equipment.KIND_CHOICES],
    "Статус": [label for _, label in Equipment.STATUS_CHOICES],
}

SERVER_COLUMNS = [
    "Имя",
    "Hostname",
    "Статус",
    "Назначение",
    "ОС",
    "CPU (ядра)",
    "RAM (ГБ)",
    "Диск (ГБ)",
    "Гипервизор",
    "Хостинг",
    "Расположение",
    "Ответственный",
    "Аренда до",
    "Стоимость/мес",
    "Теги",
    "IP-адреса",
    "Примечания",
]
SERVER_EXAMPLE = [
    "srv-web-01",
    "srv-web-01.local",
    "Активен",
    "Production",
    "Ubuntu 24.04",
    8,
    32,
    500,
    "Proxmox",
    "Хостинг А",
    "ЦОД · 1 · A-12",
    "Петров Пётр Петрович",
    "2027-01-01",
    "12000",
    "web, prod",
    "10.0.0.5|private; 203.0.113.10|public",
    "",
]
SERVER_LISTS = {
    "Статус": [label for _, label in Server.STATUS_CHOICES],
    "Назначение": [label for _, label in Server.PURPOSE_CHOICES],
    "Гипервизор": [label for _, label in Server.HYPERVISOR_CHOICES],
}

VM_COLUMNS = [
    "Имя",
    "Хост-сервер",
    "Статус",
    "Назначение",
    "ОС",
    "CPU (ядра)",
    "RAM (ГБ)",
    "Диск (ГБ)",
    "Ответственный",
    "Теги",
    "IP-адреса",
    "Примечания",
]
VM_EXAMPLE = [
    "vm-app-01",
    "srv-web-01",
    "Запущена",
    "Production",
    "Debian 12",
    4,
    16,
    200,
    "Петров Пётр Петрович",
    "app",
    "10.0.0.21|private",
    "",
]
VM_LISTS = {
    "Статус": [label for _, label in VirtualMachine.STATUS_CHOICES],
    "Назначение": [label for _, label in VirtualMachine.PURPOSE_CHOICES],
}
