"""Демонстрационные данные для проверки интерфейса."""
from django.core.management.base import BaseCommand

from apps.accounts.models import Department, Person
from apps.catalog.models import Hoster, Location, Subnet, Tag
from apps.infrastructure.models import IPAddress, Server, VirtualMachine
from apps.inventory.models import Equipment
from apps.vault.models import Credential, CredentialGroup


class Command(BaseCommand):
    help = "Создаёт демонстрационные данные"

    def handle(self, *args, **options):
        department, _ = Department.objects.get_or_create(name="ИТ-отдел")
        person, _ = Person.objects.get_or_create(
            full_name="Петров Пётр Петрович",
            defaults={"position": "Системный администратор", "department": department},
        )
        location, _ = Location.objects.get_or_create(
            building="Офис", floor="2", room="210", defaults={"name": "Серверная"}
        )
        hoster, _ = Hoster.objects.get_or_create(name="Хостинг А")
        subnet, _ = Subnet.objects.get_or_create(cidr="10.0.0.0/24", defaults={"name": "LAN", "vlan": 10})
        tag_prod, _ = Tag.objects.get_or_create(name="prod")

        equipment, _ = Equipment.objects.get_or_create(
            inventory_number="INV-0001",
            defaults={
                "kind": "laptop",
                "name": "Ноутбук бухгалтерии",
                "brand": "Lenovo",
                "model": "ThinkPad T14",
                "serial_number": "SN-DEMO-0001",
                "status": "in_use",
                "location": location,
                "assigned_to": person,
                "department": department,
            },
        )
        equipment.tags.add(tag_prod)

        server, _ = Server.objects.get_or_create(
            name="srv-web-01",
            defaults={
                "hostname": "srv-web-01.local",
                "status": "active",
                "purpose": "prod",
                "os": "Ubuntu 24.04",
                "cpu_cores": 8,
                "ram_gb": 32,
                "disk_gb": 500,
                "hypervisor": "proxmox",
                "hoster": hoster,
                "location": location,
                "responsible": person,
            },
        )
        server.tags.add(tag_prod)
        IPAddress.objects.get_or_create(
            ip="10.0.0.5", defaults={"role": "private", "subnet": subnet, "server": server}
        )

        vm, _ = VirtualMachine.objects.get_or_create(
            host_server=server,
            name="vm-app-01",
            defaults={
                "status": "running",
                "purpose": "prod",
                "os": "Debian 12",
                "cpu_cores": 4,
                "ram_gb": 16,
                "disk_gb": 200,
                "responsible": person,
            },
        )
        IPAddress.objects.get_or_create(ip="10.0.0.21", defaults={"role": "private", "subnet": subnet, "vm": vm})

        group, _ = CredentialGroup.objects.get_or_create(name="Инфраструктура")
        credential, created = Credential.objects.get_or_create(
            title="root@srv-web-01",
            defaults={
                "login": "root",
                "secret_type": "password",
                "group": group,
                "owner": person,
                "department": department,
                "status": "active",
                "rotation_days": 90,
                "service": "SSH",
            },
        )
        if created:
            credential.set_secret("Demo-Password-123")
            credential.save()
        credential.servers.add(server)
        credential.vms.add(vm)
        credential.equipment.add(equipment)

        self.stdout.write(self.style.SUCCESS("Демонстрационные данные созданы."))