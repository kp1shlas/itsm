import ipaddress

from django.contrib import admin, messages
from django.contrib.admin.options import csrf_protect_m
from django.http import HttpResponseRedirect
from django.urls import path
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from unfold.admin import ModelAdmin

from apps.core.utils import client_ip

from .models import AllowedNetwork, SavedFilter


@admin.register(AllowedNetwork)
class AllowedNetworkAdmin(ModelAdmin):
    list_display = ("cidr", "description", "is_active", "created_at", "add_my_ip_col")
    list_filter = ("is_active",)
    search_fields = ("cidr", "description")
    list_editable = ("is_active",)
    fields = ("cidr", "description", "is_active", "created_by", "created_at")
    readonly_fields = ("created_by", "created_at")

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "add-my-ip/",
                self.admin_site.admin_view(self.add_my_ip_view),
                name="core_allowednetwork_addmyip",
            )
        ]
        return custom + urls

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        from django import forms

        ip = client_ip(request)
        form.base_fields["current_ip"] = forms.CharField(
            label="Ваш текущий IP",
            initial=ip,
            disabled=True,
            required=False,
        )
        return form

    @csrf_protect_m
    def add_my_ip_view(self, request):
        ip = client_ip(request)
        try:
            net = ipaddress.ip_network(f"{ip}/128" if ":" in ip else f"{ip}/32", strict=False)
        except ValueError:
            self.message_user(request, f"Не удалось определить IP: {ip}", level=messages.ERROR)
            return HttpResponseRedirect("../")
        obj, created = AllowedNetwork.objects.get_or_create(
            cidr=str(net),
            defaults={"description": "Добавлено кнопкой «мой IP»", "created_by": request.user},
        )
        if created:
            messages.success(request, f"Добавлена сеть {net}.")
        else:
            messages.info(request, f"Сеть {net} уже была в списке.")
        self._audit(request, str(net), created)
        return HttpResponseRedirect("../")

    def _audit(self, request, cidr, created):
        try:
            from apps.auditlog.services import log_event

            log_event(
                action="allowlist_changed",
                request=request,
                details={"cidr": cidr, "created": created},
            )
        except Exception:  # pragma: no cover
            pass

    @admin.display(description="")
    def add_my_ip_col(self, obj):
        return format_html('{}', mark_safe('<a class="button" href="add-my-ip/">+ мой IP</a>'))


@admin.register(SavedFilter)
class SavedFilterAdmin(ModelAdmin):
    list_display = ("user", "section", "name", "is_default")
    list_filter = ("section", "is_default", "user")
    search_fields = ("name", "user__username")
