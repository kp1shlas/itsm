"""Доменные операции с IP-адресами."""
import ipaddress

from django.core.exceptions import ValidationError

from apps.core.utils import normalize_ip


def find_subnet_for_ip(ip: str):
    """Возвращает наиболее специфичную подсеть, содержащую IP, или None."""
    from apps.catalog.models import Subnet

    addr = ipaddress.ip_address(ip)
    best = None
    best_prefix = -1
    for subnet in Subnet.objects.all():
        try:
            net = ipaddress.ip_network(subnet.cidr, strict=False)
        except ValueError:
            continue
        if addr in net and net.prefixlen > best_prefix:
            best = subnet
            best_prefix = net.prefixlen
    return best


def sync_ip_addresses(owner, ips):
    """Синхронизирует IP-адреса владельца (Server или VirtualMachine).

    ips — список кортежей (ip, role). Удаляет отсутствующие, добавляет новые,
    проверяет конфликты с другими объектами.
    """
    from apps.infrastructure.models import IPAddress

    owner_field = "server" if owner._meta.model_name == "server" else "vm"
    desired = {}
    for ip, role in ips:
        desired[normalize_ip(ip)] = role or "private"

    existing = {obj.ip: obj for obj in owner.ip_addresses.all()}

    for ip, obj in existing.items():
        if ip not in desired:
            obj.delete()

    existing = {obj.ip: obj for obj in owner.ip_addresses.all()}
    existing_ids = [obj.pk for obj in existing.values()]

    for ip, role in desired.items():
        obj = existing.get(ip)
        if obj is not None:
            changed = False
            if obj.role != role:
                obj.role = role
                changed = True
            subnet = find_subnet_for_ip(ip)
            if subnet is not None and obj.subnet_id != subnet.pk:
                obj.subnet = subnet
                changed = True
            if changed:
                obj.save()
            continue

        conflict = IPAddress.objects.filter(ip=ip).exclude(pk__in=existing_ids).first()
        if conflict is not None:
            raise ValidationError(f"IP-адрес {ip} уже занят объектом: {conflict}.")
        IPAddress.objects.create(
            ip=ip,
            role=role,
            subnet=find_subnet_for_ip(ip),
            **{owner_field: owner},
        )