"""Дашборд админки: счётчики и предупреждения."""
from django.db.models import Count, Q


def dashboard_callback(request, context):
    context.update(
        {
            "dashboard": _collect(request),
        }
    )
    return context


def _collect(request):
    data = {"equipment": {}, "servers": 0, "vms": 0, "credentials": {}, "warnings": []}

    from apps.auditlog.models import AuditLog
    from apps.catalog.models import Subnet
    from apps.core.models import AllowedNetwork
    from apps.infrastructure.models import Server, VirtualMachine
    from apps.inventory.models import Equipment
    from apps.vault.models import Credential

    data["equipment"] = dict(
        (item["status"], item["c"]) for item in Equipment.objects.values("status").annotate(c=Count("id"))
    )
    data["servers"] = Server.objects.count()
    data["vms"] = VirtualMachine.objects.count()
    data["credentials"] = dict(
        (item["status"], item["c"]) for item in Credential.objects.values("status").annotate(c=Count("id"))
    )
    data["subnets"] = Subnet.objects.count()
    data["recent_audit"] = list(AuditLog.objects.order_by("-created_at")[:8])

    if not AllowedNetwork.objects.filter(is_active=True).exists():
        data["warnings"].append("Список разрешённых IP пуст — доступ разрешён только с локального компьютера.")
    elif AllowedNetwork.objects.filter(is_active=True, cidr="0.0.0.0/0").exists():
        data["warnings"].append("В списке есть сеть 0.0.0.0/0 — доступ открыт для всего интернета!")

    data["expiring_credentials"] = Credential.objects.filter(
        status="active", rotation_days__gt=0
    ).filter(~Q(password_changed_at=None)).count()

    return data
