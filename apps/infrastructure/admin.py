from django.contrib import admin
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from django.urls import path, reverse

from import_export.admin import ImportExportModelAdmin
from simple_history.admin import SimpleHistoryAdmin
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.import_export.forms import ExportForm, ImportForm

from apps.core.admin_mixins import BulkCreateMixin, BulkUpdateMixin, CloneMixin, GuardedModelAdminMixin
from apps.exchange.mixins import ExcelExportActionMixin, ImportAuditMixin, TemplateDownloadMixin
from apps.exchange.resources import ServerResource, VirtualMachineResource
from apps.exchange.templates_config import (
    SERVER_COLUMNS,
    SERVER_EXAMPLE,
    SERVER_LISTS,
    VM_COLUMNS,
    VM_EXAMPLE,
    VM_LISTS,
)
from apps.vault.models import Credential

from .models import IPAddress, Server, VirtualMachine


class ServerIPInline(TabularInline):
    model = IPAddress
    fk_name = "server"
    extra = 1
    fields = ("ip", "role", "subnet", "note")
    autocomplete_fields = ("subnet",)
    verbose_name = "IP-адрес"
    verbose_name_plural = "IP-адреса"
    tab = True


class VMIPInline(TabularInline):
    model = IPAddress
    fk_name = "vm"
    extra = 1
    fields = ("ip", "role", "subnet", "note")
    autocomplete_fields = ("subnet",)
    verbose_name = "IP-адрес"
    verbose_name_plural = "IP-адреса"
    tab = True


class ServerCredentialInline(TabularInline):
    model = Credential.servers.through
    fk_name = "server"
    extra = 0
    fields = ("credential",)
    autocomplete_fields = ("credential",)
    verbose_name = "Учётная запись"
    verbose_name_plural = "Учётные данные"
    tab = True


class VMCredentialInline(TabularInline):
    model = Credential.vms.through
    fk_name = "virtualmachine"
    extra = 0
    fields = ("credential",)
    autocomplete_fields = ("credential",)
    verbose_name = "Учётная запись"
    verbose_name_plural = "Учётные данные"
    tab = True


class VirtualMachineInline(TabularInline):
    model = VirtualMachine
    fk_name = "host_server"
    extra = 0
    show_change_link = True
    fields = ("name", "status", "purpose", "os", "cpu_cores", "ram_gb", "responsible")
    autocomplete_fields = ("responsible",)
    verbose_name = "Виртуальная машина"
    verbose_name_plural = "Виртуальные машины"
    tab = True


@admin.register(Server)
class ServerAdmin(
    GuardedModelAdminMixin,
    CloneMixin,
    BulkCreateMixin,
    BulkUpdateMixin,
    TemplateDownloadMixin,
    ExcelExportActionMixin,
    ImportAuditMixin,
    SimpleHistoryAdmin,
    ModelAdmin,
    ImportExportModelAdmin,
):
    resource_classes = [ServerResource]
    import_form_class = ImportForm
    export_form_class = ExportForm
    object_level_restriction = True

    template_columns = SERVER_COLUMNS
    template_example = SERVER_EXAMPLE
    template_lists = SERVER_LISTS
    template_filename = "shablon-servery.xlsx"
    export_filename = "servery.xlsx"

    list_display = ("name", "hostname", "status", "purpose", "hoster", "location", "responsible", "hypervisor")
    list_filter = ("status", "purpose", "hypervisor", "hoster", "location")
    search_fields = ("name", "hostname", "os", "notes", "ip_addresses__ip")
    autocomplete_fields = ("hoster", "location", "responsible", "tags")
    inlines = (ServerIPInline, VirtualMachineInline, ServerCredentialInline)
    actions = ("clone_selected", "bulk_update", "download_template", "export_xlsx")
    bulk_update_fields = ("status", "purpose", "hoster", "location", "responsible")
    clone_exclude = ("name", "hostname", "created_at", "updated_at")

    fieldsets = (
        ("Основное", {"fields": ("name", "hostname", "status", "purpose", "os")}),
        ("Размещение и владелец", {"fields": ("hoster", "location", "responsible", "rent_until", "monthly_cost")}),
        ("Ресурсы", {"fields": ("cpu_cores", "ram_gb", "disk_gb", "hypervisor")}),
        ("Прочее", {"fields": ("tags", "notes")}),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def import_action(self, request, *args, **kwargs):
        """Handle both initial upload and confirm form submission."""
        if not self.has_import_permission(request):
            raise PermissionDenied

        # Check if this is a confirm form submission
        if request.POST and "import_file_name" in request.POST:
            return self.process_import(request, *args, **kwargs)

        # Otherwise, use standard import flow
        return super().import_action(request, *args, **kwargs)


@admin.register(VirtualMachine)
class VirtualMachineAdmin(
    GuardedModelAdminMixin,
    CloneMixin,
    BulkCreateMixin,
    BulkUpdateMixin,
    TemplateDownloadMixin,
    ExcelExportActionMixin,
    ImportAuditMixin,
    SimpleHistoryAdmin,
    ModelAdmin,
    ImportExportModelAdmin,
):
    resource_classes = [VirtualMachineResource]
    import_form_class = ImportForm
    export_form_class = ExportForm
    object_level_restriction = True

    template_columns = VM_COLUMNS
    template_example = VM_EXAMPLE
    template_lists = VM_LISTS
    template_filename = "shablon-vm.xlsx"
    export_filename = "virtualnye-mashiny.xlsx"

    list_display = ("name", "host_server", "status", "purpose", "os", "cpu_cores", "ram_gb", "responsible")
    list_filter = ("status", "purpose", "host_server")
    search_fields = ("name", "os", "notes", "host_server__name", "ip_addresses__ip")
    autocomplete_fields = ("host_server", "responsible", "tags")
    inlines = (VMIPInline, VMCredentialInline)
    actions = ("clone_selected", "bulk_update", "download_template", "export_xlsx")
    bulk_update_fields = ("status", "purpose", "host_server", "responsible")
    clone_exclude = ("name", "created_at", "updated_at")

    fieldsets = (
        ("Основное", {"fields": ("name", "host_server", "status", "purpose", "os")}),
        ("Ресурсы", {"fields": ("cpu_cores", "ram_gb", "disk_gb")}),
        ("Прочее", {"fields": ("responsible", "tags", "notes")}),
    )

    def import_action(self, request, *args, **kwargs):
        """Handle both initial upload and confirm form submission."""
        if not self.has_import_permission(request):
            raise PermissionDenied

        if request.POST and "import_file_name" in request.POST:
            return self.process_import(request, *args, **kwargs)

        return super().import_action(request, *args, **kwargs)


@admin.register(IPAddress)
class IPAddressAdmin(ModelAdmin):
    list_display = ("ip", "role", "subnet", "server", "vm", "note")
    list_filter = ("role", "subnet")
    search_fields = ("ip", "note", "server__name", "vm__name")
    autocomplete_fields = ("subnet", "server", "vm")
