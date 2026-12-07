"""Миксины для ModelAdmin: объектные права, клонирование, массовое создание, массовое изменение."""
from django import forms
from django.contrib import admin, messages
from django.contrib.admin.options import csrf_protect_m
from django.db import transaction
from django.forms.models import fields_for_model
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import path, reverse

from guardian.shortcuts import get_objects_for_user

from apps.core.services import clone_instance, render_name_template


class GuardedModelAdminMixin:
    """Ограничивает списки и операции объектными правами для object_level_only."""

    object_level_restriction = False

    def _is_restricted(self, request):
        user = getattr(request, "user", None)
        return bool(
            self.object_level_restriction
            and user
            and user.is_authenticated
            and not user.is_superuser
            and getattr(user, "object_level_only", False)
        )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if self._is_restricted(request):
            opts = self.opts
            perms = [
                f"{opts.app_label}.view_{opts.model_name}",
                f"{opts.app_label}.change_{opts.model_name}",
            ]
            qs = get_objects_for_user(request.user, perms, klass=qs, any_perm=True).distinct()
        return qs

    def has_view_permission(self, request, obj=None):
        base = super().has_view_permission(request, obj)
        if not base:
            return False
        if obj is not None and self._is_restricted(request):
            opts = self.opts
            return any(
                request.user.has_perm(p, obj)
                for p in (
                    f"{opts.app_label}.view_{opts.model_name}",
                    f"{opts.app_label}.change_{opts.model_name}",
                )
            )
        return base

    def has_change_permission(self, request, obj=None):
        base = super().has_change_permission(request, obj)
        if not base:
            return False
        if obj is not None and self._is_restricted(request):
            return request.user.has_perm(f"{self.opts.app_label}.change_{self.opts.model_name}", obj)
        return base

    def has_delete_permission(self, request, obj=None):
        base = super().has_delete_permission(request, obj)
        if not base:
            return False
        if obj is not None and self._is_restricted(request):
            return request.user.has_perm(f"{self.opts.app_label}.delete_{self.opts.model_name}", obj)
        return base


class CloneMixin:
    """Клонирование одной записи из списка и через ?copy=<pk>."""

    clone_exclude = ("name", "hostname", "serial_number", "inventory_number", "created_at", "updated_at")

    @admin.action(description="Создать копию")
    def clone_selected(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, "Выберите ровно одну запись для копирования.", level=messages.WARNING)
            return
        obj = queryset.first()
        url = reverse(f"admin:{self.opts.app_label}_{self.opts.model_name}_add")
        return HttpResponseRedirect(f"{url}?copy={obj.pk}")

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        copy_id = request.GET.get("copy")
        if not copy_id:
            return initial
        try:
            obj = self.model.objects.get(pk=copy_id)
        except self.model.DoesNotExist:
            return initial

        initial.update(_clone_to_initial(self.model, obj, self.clone_exclude))
        if hasattr(obj, "name"):
            initial["name"] = f"Копия {getattr(obj, 'name', '')}".strip()
        return initial


def _clone_to_initial(model, obj, exclude):
    from apps.core.services import build_clone_fields

    data = build_clone_fields(model, obj, exclude)
    for field in model._meta.many_to_many:
        if field.name in exclude:
            continue
        data[field.name] = list(getattr(obj, field.name).all())
    return data


class BulkCreateMixin:
    """Массовое создание N копий по образцу."""

    bulk_create_exclude = ("name", "hostname", "serial_number", "inventory_number", "created_at", "updated_at")

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "bulk-create/",
                self.admin_site.admin_view(self.bulk_create_view),
                name=f"{self.opts.app_label}_{self.opts.model_name}_bulkcreate",
            )
        ]
        return custom + urls

    @csrf_protect_m
    def bulk_create_view(self, request):
        from apps.core.forms import BulkCreateForm

        form = BulkCreateForm(data=request.POST or None, model=self.model)

        if request.method == "POST" and form.is_valid():
            base = form.cleaned_data["base"]
            count = form.cleaned_data["count"]
            start = form.cleaned_data["start_index"]
            template = form.cleaned_data["name_template"]

            created, skipped = 0, []
            try:
                with transaction.atomic():
                    for i in range(start, start + count):
                        name = render_name_template(template, getattr(base, "name", ""), i)
                        try:
                            clone_instance(
                                self.model,
                                base,
                                self.bulk_create_exclude,
                                overrides={"name": name},
                            )
                            created += 1
                        except Exception as exc:  # noqa: BLE001 - собираем причину
                            skipped.append(f"{name}: {exc}")
                            if created == 0 and not skipped:
                                raise
            except Exception as exc:  # noqa: BLE001
                self.message_user(request, f"Ошибка массового создания: {exc}", level=messages.ERROR)
                return render(
                    request,
                    "admin/core/bulk_create.html",
                    {"form": form, "opts": self.opts, "title": "Массовое создание"},
                )

            if skipped:
                self.message_user(
                    request,
                    f"Создано записей: {created}. Пропущено: {len(skipped)} — {'; '.join(skipped[:5])}",
                    level=messages.WARNING,
                )
            else:
                self.message_user(request, f"Создано записей: {created}.", level=messages.SUCCESS)
            self._audit_bulk(request, created)
            return HttpResponseRedirect(reverse(f"admin:{self.opts.app_label}_{self.opts.model_name}_changelist"))

        return render(
            request,
            "admin/core/bulk_create.html",
            {"form": form, "opts": self.opts, "title": "Массовое создание"},
        )

    def _audit_bulk(self, request, count):
        try:
            from apps.auditlog.services import log_event

            log_event(
                action="bulk_create",
                request=request,
                target_model=f"{self.opts.app_label}.{self.opts.model_name}",
                details={"count": count},
            )
        except Exception:  # pragma: no cover
            pass


class BulkUpdateMixin:
    """Массовое изменение полей у выбранных записей."""

    bulk_update_fields = ()

    @admin.action(description="Изменить поля у выбранных…")
    def bulk_update(self, request, queryset):
        request.session["bulk_update_ids"] = list(queryset.values_list("pk", flat=True))
        request.session["bulk_update_model"] = f"{self.opts.app_label}.{self.opts.model_name}"
        return HttpResponseRedirect(
            reverse(f"admin:{self.opts.app_label}_{self.opts.model_name}_bulkupdate")
        )

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "bulk-update/",
                self.admin_site.admin_view(self.bulk_update_view),
                name=f"{self.opts.app_label}_{self.opts.model_name}_bulkupdate",
            )
        ]
        return custom + urls

    def _bulk_update_form_class(self):
        fields = fields_for_model(self.model, fields=self.bulk_update_fields)
        for name, field in fields.items():
            field.required = False
            field.label = self.model._meta.get_field(name).verbose_name
        return type("BulkUpdateForm", (forms.Form,), fields)

    @csrf_protect_m
    def bulk_update_view(self, request):
        ids = request.session.get("bulk_update_ids") or []
        model_label = request.session.get("bulk_update_model", "")
        if model_label != f"{self.opts.app_label}.{self.opts.model_name}" or not ids:
            self.message_user(request, "Сначала выберите записи в списке.", level=messages.WARNING)
            return HttpResponseRedirect(reverse(f"admin:{self.opts.app_label}_{self.opts.model_name}_changelist"))

        form_class = self._bulk_update_form_class()
        form = form_class(request.POST or None)

        if request.method == "POST" and form.is_valid():
            updates = {}
            for name, value in form.cleaned_data.items():
                if value not in (None, ""):
                    updates[name] = value
            queryset = self.model.objects.filter(pk__in=ids)
            count = queryset.count()
            if updates:
                queryset.update(**updates)
            self.message_user(
                request,
                f"Обновлено записей: {count}. Изменены поля: {', '.join(updates) or '—'}",
                level=messages.SUCCESS,
            )
            self._audit_bulk_update(request, count, updates)
            return HttpResponseRedirect(reverse(f"admin:{self.opts.app_label}_{self.opts.model_name}_changelist"))

        return render(
            request,
            "admin/core/bulk_update.html",
            {"form": form, "opts": self.opts, "title": "Массовое изменение"},
        )

    def _audit_bulk_update(self, request, count, updates):
        try:
            from apps.auditlog.services import log_event

            log_event(
                action="bulk_create",
                request=request,
                target_model=f"{self.opts.app_label}.{self.opts.model_name}",
                details={"count": count, "fields": updates},
            )
        except Exception:  # pragma: no cover
            pass
