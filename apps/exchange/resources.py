"""Ресурсы импорта/экспорта Excel. Учётные данные в обмен не входят."""
from django.core.exceptions import ValidationError
from import_export import fields, resources
from import_export.fields import Field

from apps.accounts.models import Department, Person
from apps.catalog.models import Hoster, Location, Subnet, Tag
from apps.core.utils import format_ip_list, parse_ip_list
from apps.infrastructure.models import Server, VirtualMachine
from apps.infrastructure.services import sync_ip_addresses
from apps.inventory.models import Equipment

from .widgets import (
    AutoCreateFKWidget,
    AutoCreateM2MWidget,
    ChoiceLabelWidget,
    HostServerFKWidget,
    PersonFKWidget,
    SubnetFKWidget,
)


def _clean(value):
    return ("" if value is None else str(value)).strip()


class IPListField(Field):
    """Колонка «IP-адреса» — обрабатывается вручную, не пишется напрямую."""

    def save(self, obj, data, is_m2m=False, **kwargs):
        return None


class BaseITAMResource(resources.ModelResource):
    IP_COLUMN = "IP-адреса"

    class Meta:
        skip_unchanged = False
        report_skipped = True
        use_transactions = True
        clean_model_instances = True

    def get_ip_value(self, row):
        for key in (self.IP_COLUMN, self.IP_COLUMN.lower()):
            if key in row:
                return _clean(row.get(key))
        return ""

    def before_import_row(self, row, **kwargs):
        super().before_import_row(row, **kwargs)
        raw_ips = self.get_ip_value(row)
        if raw_ips:
            try:
                row["_itam_ips"] = parse_ip_list(raw_ips)
            except ValidationError as exc:
                raise ValidationError(f"Некорректный список IP-адресов: {exc.messages[0]}") from exc

    def after_save_instance(self, instance, row, **kwargs):
        super().after_save_instance(instance, row, **kwargs)
        if kwargs.get("dry_run"):
            return
        ips = row.get("_itam_ips")
        if ips is None:
            return
        try:
            sync_ip_addresses(instance, ips)
        except ValidationError as exc:
            raise ValidationError(f"Ошибка синхронизации IP-адресов: {exc.messages[0]}") from exc


class EquipmentResource(BaseITAMResource):
    kind = Field(attribute="kind", column_name="Тип", widget=ChoiceLabelWidget(Equipment.KIND_CHOICES, default="other"))
    name = Field(attribute="name", column_name="Название")
    brand = Field(attribute="brand", column_name="Производитель")
    model_name = Field(attribute="model", column_name="Модель")
    serial_number = Field(attribute="serial_number", column_name="Серийный номер")
    inventory_number = Field(attribute="inventory_number", column_name="Инвентарный номер")
    status = Field(attribute="status", column_name="Статус", widget=ChoiceLabelWidget(Equipment.STATUS_CHOICES, default="in_use"))
    location = Field(attribute="location", column_name="Локация", widget=AutoCreateFKWidget(Location, "name"))
    assigned_to = Field(attribute="assigned_to", column_name="На ком записано", widget=PersonFKWidget(Person, "full_name"))
    department = Field(attribute="department", column_name="Подразделение", widget=AutoCreateFKWidget(Department, "name"))
    purchase_date = Field(attribute="purchase_date", column_name="Дата покупки")
    warranty_until = Field(attribute="warranty_until", column_name="Гарантия до")
    supplier = Field(attribute="supplier", column_name="Поставщик")
    cost = Field(attribute="cost", column_name="Стоимость")
    network_name = Field(attribute="network_name", column_name="Сетевое имя")
    tags = Field(attribute="tags", column_name="Теги", widget=AutoCreateM2MWidget(Tag, field="name", separator=","))
    notes = Field(attribute="notes", column_name="Примечания")

    class Meta(BaseITAMResource.Meta):
        model = Equipment
        import_id_fields = ("inventory_number",)
        fields = (
            "kind",
            "name",
            "brand",
            "model_name",
            "serial_number",
            "inventory_number",
            "status",
            "location",
            "assigned_to",
            "department",
            "purchase_date",
            "warranty_until",
            "supplier",
            "cost",
            "network_name",
            "tags",
            "notes",
        )

    def get_instance(self, instance_loader, row):
        inv = _clean(row.get("Инвентарный номер"))
        serial = _clean(row.get("Серийный номер"))
        if inv:
            obj = Equipment.objects.filter(inventory_number__iexact=inv).first()
            if obj:
                return obj
        if serial:
            return Equipment.objects.filter(serial_number__iexact=serial).first()
        return None


class ServerResource(BaseITAMResource):
    name = Field(attribute="name", column_name="Имя")
    hostname = Field(attribute="hostname", column_name="Hostname")
    status = Field(attribute="status", column_name="Статус", widget=ChoiceLabelWidget(Server.STATUS_CHOICES, default="active"))
    purpose = Field(attribute="purpose", column_name="Назначение", widget=ChoiceLabelWidget(Server.PURPOSE_CHOICES, default="prod"))
    os = Field(attribute="os", column_name="ОС")
    cpu_cores = Field(attribute="cpu_cores", column_name="CPU (ядра)")
    ram_gb = Field(attribute="ram_gb", column_name="RAM (ГБ)")
    disk_gb = Field(attribute="disk_gb", column_name="Диск (ГБ)")
    hypervisor = Field(attribute="hypervisor", column_name="Гипервизор", widget=ChoiceLabelWidget(Server.HYPERVISOR_CHOICES, default="none"))
    hoster = Field(attribute="hoster", column_name="Хостинг", widget=AutoCreateFKWidget(Hoster, "name"))
    location = Field(attribute="location", column_name="Расположение", widget=AutoCreateFKWidget(Location, "name"))
    responsible = Field(attribute="responsible", column_name="Ответственный", widget=PersonFKWidget(Person, "full_name"))
    rent_until = Field(attribute="rent_until", column_name="Аренда до")
    monthly_cost = Field(attribute="monthly_cost", column_name="Стоимость/мес")
    tags = Field(attribute="tags", column_name="Теги", widget=AutoCreateM2MWidget(Tag, field="name", separator=","))
    ip_addresses = IPListField(attribute="ip_addresses", column_name="IP-адреса")
    notes = Field(attribute="notes", column_name="Примечания")

    class Meta(BaseITAMResource.Meta):
        model = Server
        import_id_fields = ("hostname",)
        fields = (
            "name",
            "hostname",
            "status",
            "purpose",
            "os",
            "cpu_cores",
            "ram_gb",
            "disk_gb",
            "hypervisor",
            "hoster",
            "location",
            "responsible",
            "rent_until",
            "monthly_cost",
            "tags",
            "ip_addresses",
            "notes",
        )

    def get_instance(self, instance_loader, row):
        hostname = _clean(row.get("Hostname"))
        name = _clean(row.get("Имя"))
        if hostname:
            obj = Server.objects.filter(hostname__iexact=hostname).first()
            if obj:
                return obj
        if name:
            return Server.objects.filter(name__iexact=name).first()
        return None

    def dehydrate_ip_addresses(self, obj):
        return format_ip_list(obj.ip_addresses.all().order_by("ip"))


class VirtualMachineResource(BaseITAMResource):
    name = Field(attribute="name", column_name="Имя")
    host_server = Field(attribute="host_server", column_name="Хост-сервер", widget=HostServerFKWidget(Server, "name"))
    status = Field(attribute="status", column_name="Статус", widget=ChoiceLabelWidget(VirtualMachine.STATUS_CHOICES, default="running"))
    purpose = Field(attribute="purpose", column_name="Назначение", widget=ChoiceLabelWidget(VirtualMachine.PURPOSE_CHOICES, default="prod"))
    os = Field(attribute="os", column_name="ОС")
    cpu_cores = Field(attribute="cpu_cores", column_name="CPU (ядра)")
    ram_gb = Field(attribute="ram_gb", column_name="RAM (ГБ)")
    disk_gb = Field(attribute="disk_gb", column_name="Диск (ГБ)")
    responsible = Field(attribute="responsible", column_name="Ответственный", widget=PersonFKWidget(Person, "full_name"))
    tags = Field(attribute="tags", column_name="Теги", widget=AutoCreateM2MWidget(Tag, field="name", separator=","))
    ip_addresses = IPListField(attribute="ip_addresses", column_name="IP-адреса")
    notes = Field(attribute="notes", column_name="Примечания")

    class Meta(BaseITAMResource.Meta):
        model = VirtualMachine
        import_id_fields = ("name",)
        fields = (
            "name",
            "host_server",
            "status",
            "purpose",
            "os",
            "cpu_cores",
            "ram_gb",
            "disk_gb",
            "responsible",
            "tags",
            "ip_addresses",
            "notes",
        )

    def get_instance(self, instance_loader, row):
        host = _clean(row.get("Хост-сервер"))
        name = _clean(row.get("Имя"))
        if host and name:
            return VirtualMachine.objects.filter(
                name__iexact=name, host_server__name__iexact=host
            ).first()
        return None

    def dehydrate_ip_addresses(self, obj):
        return format_ip_list(obj.ip_addresses.all().order_by("ip"))
