"""Создание базовых ролей, разрешённых сетей и суперпользователя."""
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.crypto import get_random_string


ROLE_SPECS = {
    "Администраторы": {"all_models": True},
    "Операторы оборудования": {
        "permissions": {
            "inventory": [("equipment", ("view", "add", "change", "delete"))],
            "catalog": [("location", ("view",)), ("hoster", ("view",)), ("tag", ("view",)), ("subnet", ("view",))],
            "accounts": [("person", ("view",)), ("department", ("view",))],
        },
        "object_level_only": False,
    },
    "Серверные инженеры": {
        "permissions": {
            "infrastructure": [
                ("server", ("view", "add", "change", "delete")),
                ("virtualmachine", ("view", "add", "change", "delete")),
                ("ipaddress", ("view", "add", "change", "delete")),
            ],
            "catalog": [("location", ("view",)), ("hoster", ("view",)), ("tag", ("view",)), ("subnet", ("view",))],
            "inventory": [("equipment", ("view",))],
            "vault": [("credential", ("view",)), ("credentialgroup", ("view",))],
        },
        "object_level_only": True,
    },
    "Аудиторы": {
        "permissions": {
            "inventory": [("equipment", ("view",))],
            "infrastructure": [("server", ("view",)), ("virtualmachine", ("view",)), ("ipaddress", ("view",))],
            "vault": [("credential", ("view",)), ("credentialgroup", ("view",))],
            "catalog": [("location", ("view",)), ("hoster", ("view",)), ("tag", ("view",)), ("subnet", ("view",))],
            "accounts": [("person", ("view",)), ("department", ("view",))],
            "auditlog": [("auditlog", ("view",))],
        },
        "object_level_only": False,
    },
}


class Command(BaseCommand):
    help = "Создаёт роли, разрешённые сети и (опционально) суперпользователя"

    def add_arguments(self, parser):
        parser.add_argument("--admin-username", default="", help="Создать суперпользователя с этим логином")
        parser.add_argument("--admin-password", default="", help="Пароль суперпользователя (иначе сгенерируется)")

    @transaction.atomic
    def handle(self, *args, **options):
        self._seed_networks()
        self._seed_roles()
        if options["admin_username"]:
            self._create_admin(options["admin_username"], options["admin_password"])
        self.stdout.write(self.style.SUCCESS("Готово."))

    def _seed_networks(self):
        from apps.core.models import AllowedNetwork

        networks = [
            ("127.0.0.0/8", "Локальный компьютер"),
            ("::1/128", "Локальный компьютер (IPv6)"),
            ("10.0.0.0/8", "Частная сеть 10.x"),
            ("172.16.0.0/12", "Частная сеть 172.16–172.31"),
            ("192.168.0.0/16", "Частная сеть 192.168.x"),
        ]
        for cidr, description in networks:
            AllowedNetwork.objects.get_or_create(cidr=cidr, defaults={"description": description})
        self.stdout.write("Разрешённые сети проверены.")

    def _seed_roles(self):
        for role_name, spec in ROLE_SPECS.items():
            group, _ = Group.objects.get_or_create(name=role_name)
            if spec.get("all_models"):
                group.permissions.set(Permission.objects.all())
            else:
                perms = []
                for app_label, models in spec.get("permissions", {}).items():
                    for model_name, actions in models:
                        for action in actions:
                            codename = f"{action}_{model_name}"
                            perm = Permission.objects.filter(
                                content_type__app_label=app_label, codename=codename
                            ).first()
                            if perm:
                                perms.append(perm)
                            else:
                                self.stderr.write(f"Не найдено право: {app_label}.{codename}")
                group.permissions.set(perms)
            self.stdout.write(f"Роль «{role_name}»: прав {group.permissions.count()}")

            # Флаг объектных ограничений у существующих участников роли
            from apps.accounts.models import User

            for user in group.user_set.all():
                if user.object_level_only != spec.get("object_level_only", False):
                    user.object_level_only = spec.get("object_level_only", False)
                    user.save(update_fields=["object_level_only"])

        # Специальное право на показ секретов — администраторам
        admins = Group.objects.get(name="Администраторы")
        reveal = Permission.objects.filter(
            content_type__app_label="vault", codename="reveal_credential"
        ).first()
        if reveal:
            admins.permissions.add(reveal)

    def _create_admin(self, username, password):
        from apps.accounts.models import User

        password = password or get_random_string(14, "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789")
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"full_name": username, "is_staff": True, "is_superuser": True, "must_change_password": True},
        )
        if created:
            user.set_password(password)
            user.must_change_password = True
            user.save()
            self.stdout.write(self.style.WARNING(f"Суперпользователь {username} создан. Пароль: {password}"))
            self.stdout.write("Смените пароль при первом входе.")
        else:
            self.stdout.write(f"Пользователь {username} уже существует.")