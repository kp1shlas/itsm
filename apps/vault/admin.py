from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from simple_history.admin import SimpleHistoryAdmin
from unfold.admin import ModelAdmin

from apps.core.admin_mixins import CloneMixin, GuardedModelAdminMixin
from apps.core.current_user import get_current_user

from .forms import CredentialAdminForm
from .models import Credential, CredentialGroup
from .views import has_reveal_permission


class VaultMedia:
    js = ("js/vault.js",)


@admin.register(CredentialGroup)
class CredentialGroupAdmin(ModelAdmin):
    list_display = ("name", "parent", "description")
    search_fields = ("name", "description")
    autocomplete_fields = ("parent",)


@admin.register(Credential)
class CredentialAdmin(GuardedModelAdminMixin, CloneMixin, SimpleHistoryAdmin, ModelAdmin):
    form = CredentialAdminForm
    object_level_restriction = True
    list_display = (
        "title",
        "login",
        "secret_type",
        "group",
        "status",
        "has_secret_col",
        "rotation_col",
        "owner",
        "links_count",
    )
    list_filter = ("secret_type", "status", "group", "owner", "department")
    search_fields = ("title", "login", "service", "url", "owner__full_name")
    autocomplete_fields = ("group", "owner", "department", "equipment", "servers", "vms")
    readonly_fields = ("secret_status", "secret_actions", "password_changed_at_display")
    clone_exclude = ("title", "secret_encrypted", "recovery_note_encrypted", "password_changed_at")
    actions = ("clone_selected",)

    fieldsets = (
        ("Основное", {"fields": ("title", "login", "secret_type", "status", "group", "url", "service")}),
        (
            "Секрет",
            {
                "fields": ("secret", "secret_status", "secret_actions", "recovery_note", "password_changed_at_display", "rotation_days"),
                "description": "Пароли хранятся в зашифрованном виде, не экспортируются и не показываются в списках.",
            },
        ),
        ("Где используется", {"fields": ("equipment", "servers", "vms")}),
        ("Ответственные", {"fields": ("owner", "department")}),
        ("Прочее", {"fields": ("notes",)}),
    )

    class Media(VaultMedia):
        pass

    def get_readonly_fields(self, request, obj=None):
        return list(super().get_readonly_fields(request, obj))

    @admin.display(description="Секрет")
    def has_secret_col(self, obj):
        return "••••••" if obj.has_secret() else "—"

    @admin.display(description="Ротация")
    def rotation_col(self, obj):
        if not obj.rotation_days or not obj.password_changed_at:
            return "—"
        return "Просрочена" if obj.rotation_overdue else "OK"

    @admin.display(description="Связи")
    def links_count(self, obj):
        return obj.equipment.count() + obj.servers.count() + obj.vms.count()

    @admin.display(description="Статус секрета")
    def secret_status(self, obj):
        if obj is None or not obj.pk:
            return "—"
        if obj.has_secret():
            changed = obj.password_changed_at.strftime("%d.%m.%Y") if obj.password_changed_at else "дата неизвестна"
            return f"Секрет задан (изменён {changed})"
        return "Секрет не задан — задайте его в поле выше."

    @admin.display(description="Изменён")
    def password_changed_at_display(self, obj):
        if obj is None or not obj.password_changed_at:
            return "—"
        return obj.password_changed_at.strftime("%d.%m.%Y")

    @admin.display(description="Действия с секретом")
    def secret_actions(self, obj):
        if obj is None or not obj.pk:
            return "—"
        user = get_current_user()
        if not user or not has_reveal_permission(user, obj):
            return "Нет прав на показ секрета. Обратитесь к администратору."
        reveal_url = reverse("credential_reveal", args=[obj.pk])
        copy_url = reverse("credential_copy", args=[obj.pk])
        return format_html(
            '<div class="itam-secret-widget">'
            '<button type="button" class="itam-secret-btn button" data-action="reveal" data-url="{}">Показать</button> '
            '<button type="button" class="itam-secret-btn button" data-action="copy" data-url="{}">Копировать</button>'
            '<div class="itam-secret-value" aria-live="polite"></div>'
            "</div>",
            reveal_url,
            copy_url,
        )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
        if form.cleaned_data.get("secret"):
            try:
                from apps.auditlog.services import log_event

                log_event(
                    "credential_changed",
                    request=request,
                    actor=request.user,
                    target=obj,
                    target_model="vault.credential",
                )
            except Exception:  # pragma: no cover
                pass
